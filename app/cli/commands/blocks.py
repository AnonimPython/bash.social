
#* Block/unblock commands. /block asks for /y confirmation, /unblock does not.
#/ Команды блокировки. /block требует подтверждения /y, /unblock — нет.
from app.cli import confirm
from app.cli.helpers import usage_hint
from app.cli.registry import command
from app.exceptions import CliError
from app.services import block_service
from app.utils.lines import dim, err, ok
from app.utils.validators import validate_nick


#* Returns the nick of the open DM partner, if any.
#/ Возвращает ник собеседника из открытой лички, если она есть.
def _chat_partner(ctx) -> str | None:
    if ctx.chat and ctx.chat.get("kind") == "dm":
        return ctx.chat.get("name")
    return None


#* Asks for confirmation first, so a block can't happen by accident.
#/ Сначала просит подтверждение, чтобы блок не случился случайно.
@command(
    "block",
    aliases=("ban",),
    usage="/block [<ник>]",
    help="Блокирует пользователя (подтверждение /y). Можно из чата с ним.",
    group="БЕЗОПАСНОСТЬ",
)
async def cmd_block(ctx, args):
    nick = args[0] if args else _chat_partner(ctx)
    if not nick:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        target = await block_service.resolve_target(db, validate_nick(nick), ctx.user)
        if await block_service.has_block(db, ctx.user.id, target.id):
            raise CliError(f"«{target.nick}» уже в твоём чёрном списке.")

    await confirm.request(
        ctx.redis, ctx.user.id, "block", target_id=target.id, nick=target.nick
    )
    return [
        err(f"Заблокировать «{target.nick}»?"),
        err("Он(а) не сможет писать тебе личные сообщения."),
        err("Подтверди: /y — заблокировать · /n — отмена"),
    ]


#* Unblock is instant and needs no confirmation, it only restores access.
#/ Разблокировка мгновенная и без подтверждения: просто возвращает доступ.
@command(
    "unblock",
    aliases=("unban",),
    usage="/unblock [<ник>]",
    help="Разблокирует пользователя. Можно из чата с ним.",
    group="БЕЗОПАСНОСТЬ",
)
async def cmd_unblock(ctx, args):
    nick = args[0] if args else _chat_partner(ctx)
    if not nick:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        target = await block_service.resolve_target(db, validate_nick(nick), ctx.user)
        await block_service.unblock_user(db, ctx.user, target)

    return [
        ok(f"«{target.nick}» разблокирован(а)."),
        dim("Он(а) снова может писать тебе личные сообщения."),
    ]
