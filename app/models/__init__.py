
#* Model imports so create_all sees every table.
#/ Импорт моделей, чтобы create_all видел все таблицы.

from app.models.block import Block
from app.models.friendship import Friendship
from app.models.group import Group, GroupMember
from app.models.message import Message
from app.models.user import User

#* Importing every model here guarantees Base.metadata.create_all sees them all.
#? Импорт всех моделей здесь гарантирует, что create_all увидит каждую из них.
