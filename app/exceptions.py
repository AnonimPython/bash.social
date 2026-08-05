
#* Domain error raised by services and commands.
#/ Доменная ошибка, которую поднимают сервисы и команды.
class CliError(Exception):

    #* items — mix of plain strings and ready-made line dicts.
    #/ items — смесь обычных строк и готовых словарей строк вывода.
    def __init__(self, *items):
        self.items = items
        super().__init__(str(items))
