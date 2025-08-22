import pytest
import json
import tempfile
import os
from decimal import Decimal
from unittest.mock import mock_open, patch
from script import initializing, data_parsing, create_report

# Тестирование правильности считывания командной строки
@pytest.fixture
def mock_sys_argv():
    # Фикстура контролирует задание аргументов командной строки и заменяет этим значением 'sys.argv'
    test_args = ['script.py', '-f', 'example.log', '-r', 'average',
                 '-d', '2025/06/22', '-a', 'url']
    with patch('sys.argv', test_args):
        yield

# с аргументами в строке
def test_initializing_with_args(mock_sys_argv):
    attrs, files = initializing()
    assert files == ['example.log']
    assert attrs['report'] == 'average'
    assert attrs['date'] == '2025/06/22'
    assert attrs['add'] == 'url'

# без переданных аргументов в строке
def test_initializing_without_args():
    test_args = ['script.py']
    with patch('sys.argv', test_args), pytest.raises(SystemExit):
        initializing()


# Тест на правильность парсинга данных с применением фильтрации по дате
@pytest.fixture
def temp_json_file():
    # Фикстура контролирует имитирующие лог данные и создает временный файл для чтения
    data_entries = [
        {"@timestamp": "2025-06-22T13:59:48+00:00", "status": 200, "url": "/api/homeworks/...", "request_method": "GET",
         "response_time": 0.2, "http_user_agent": "..."},
        {"@timestamp": "2025-06-22T13:59:51+00:00", "status": 200, "url": "/api/context/...", "request_method": "GET",
         "response_time": 0.036, "http_user_agent": "..."},
        {"@timestamp": "2025-06-21T13:59:51+00:00", "status": 200, "url": "/api/homeworks/...", "request_method": "GET",
         "response_time": 0.06, "http_user_agent": "..."}
    ]

    # Создание временного файла под запись данных и передача его в сам тест
    output_file = tempfile.NamedTemporaryFile(mode='w', delete=False)
    try:
        for entry in data_entries:
            output_file.write(json.dumps(entry) + '\n')
        output_file.close()
        yield output_file.name
    finally:
        os.remove(output_file.name)

def test_data_parsing(temp_json_file):
    table, group = data_parsing([temp_json_file], attrs={'date': '2025-06-22'})

    expected_groups = {'/api/homeworks/...', '/api/context/...'}
    result_groups = {row[0] for row in table}
    assert result_groups == expected_groups

    for row in table:
        group, count, avg_response_time = row
        if group == '/api/homeworks/...':
            assert count == 1
            assert Decimal(str(avg_response_time)) == Decimal(str(0.2 / count))
        elif group == '/api/context/...':
            assert count == 1
            assert Decimal(str(avg_response_time)) == Decimal(str(0.036 / count))


# Фикстура, возвращающая тестовые данные таблицы
@pytest.fixture
def test_table():
    test_table = [
        ('/api/homeworks/...', 4, Decimal('0.032')),
        ('/api/context/...', 7, Decimal('0.201'))
    ]
    return test_table


# Тест для проверки работы функции, создающей отчет
def test_create_report(test_table):

    # Создание мок объекта для имитации открытия файла
    mock_open_obj = mock_open()

    # Подмена встроенной open на созданный мок объект
    with patch('builtins.open', mock_open_obj):
        create_report(test_table, {'report': 'test_report'}, group='url')

    # Проверка того, что функция была вызвана с корректными аргументами
    mock_open_obj.assert_called_with('test_report', 'a', encoding='utf-8')

    file = mock_open_obj()

    # Сбор всех строк, "записанных" в файл методом write, в 1 объект строки для дальнейшей проверки
    written_lines = [call.args[0] for call in file.write.call_args_list]
    file_content = ''.join(written_lines)

    assert 'url' in file_content
    assert '/api/homeworks/...' in file_content and '/api/context/...' in file_content