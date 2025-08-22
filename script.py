import argparse
import json
from decimal import Decimal
from tabulate import tabulate

def initializing():
    # Создание объекта argparse и добавление аргументов
    description = 'purpose: parses log-files and creates grouped up report with needed data as table'
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--file', '-f', type=str,
                        help='path to the input file', nargs='*')
    parser.add_argument('--report', '-r', type=str,
                        help='name of the output report')
    parser.add_argument('--date', '-d', type=str,
                        help='datetime criteria to filter data in "YYYY/MM/DD" format')
    parser.add_argument('--add', '-a', type=str,
                        help='data to group up the report')

    # Считывание переданных в командную строку аргументов
    test_input = ['-f','example1.log', '-raverage']
    args = parser.parse_args()
    files = args.file

    # Превращение объекта Namespace в словарь и вывод --help
    # Если скрипт был вызван без каких-либо аргументов
    attrs_dict = vars(args)
    attrs_values = attrs_dict.values()
    # if all(attr is None for attr in attrs_values):
    #     parser.print_help()

    # Возвращаются словарь объекта Namespace и пути к input-файлам
    return attrs_dict, files

def data_parsing(files: list, group_by: str = 'url', date_filter=False , attrs: dict = None):
    # Создание словаря для хранения необходимых распарсенных данных
    data_dict = {}
    if attrs.get('add'):
        group_by = attrs['add']
    if attrs.get('date'):
        date_filter = attrs['date']
    print(date_filter)
    # Считывание информации из переданных файлов по одной строке
    for file in files:
        with open(file, 'r', encoding='utf-8') as inp:
            for entry in inp:
                entry = entry.strip()
                # Перевод данных в словарь python
                data = json.loads(entry)

                # Отбор данных по заданной дате
                if date_filter and date_filter not in data['@timestamp']:
                    continue

                # Задается тот тип данных из лога, по которому будет сгруппирован отчет
                group = data.get(group_by, None)
                data_dict[group] = data_dict.get(group, {})

                # Считывается время обращения и прибавляется к общему для группы
                response_time = data.get('response_time', None)
                data_dict[group]['response_time'] = (
                    data_dict[group].get(
                        'response_time',
                        Decimal(response_time).quantize(Decimal('0.001'))
                    ) + Decimal(response_time).quantize(Decimal('0.001'))
                )

                # Ведется счетчик обращений
                data_dict[group]['count'] = data_dict[group].get('count', 1) + 1

    # Перевод данных в список кортежей для модуля tabulate
    table = []
    for key, value in data_dict.items():
        avg_response_time = (value['response_time'] / value['count']).quantize(Decimal('0.001'))
        table.append((key, value['count'], avg_response_time))

    # Возвращает данные и строку, по которой будет сгруппирован отчет
    return table, group_by

def create_report(iterable, attrs, group: str = 'handler'):
    table = tabulate(iterable, headers=[group, 'total', 'avg_response_time'], showindex=True)
    report_name = attrs.get('report', 'report_name')

    # Вывод таблицы в консоль
    print(table)

    # Запись данных в файл
    # with open(report_name, 'w', encoding='utf-8') as output:
    #     output.write(table)

def main():
    attributes, files = initializing()
    table, group = data_parsing(files, attrs=attributes)
    create_report(table, attributes, group)

if __name__ == '__main__':
    main()