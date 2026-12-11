import sys
import shutil
import random
from datetime import datetime, timedelta
from pathlib import Path
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from pwdlib import PasswordHash

from config import (
    DB_PATH,
    ItemType,
    LotStatus,
    DEFAULT_ICON_PATH,
    DEFAULT_AVATAR_PATH,
    DEFAULT_COLOR,
    DEFAULT_WEIGHT,
)
from app.models import (
    Base,
    Group,
    ItemClass,
    Rarity,
    Item,
    User,
    Profile,
    Inventory,
    Lot,
    History,
    Message,
)
from schemas import ItemCreate, RarityCreate
from exampleData import GROUPS_DATA, ITEM_CLASSES_DATA, RARITIES_DATA, ITEMS_DATA, MESSAGES_DATA, BOTS_DATA

BASE_DIR = Path(DB_PATH).resolve().parent
EXAMPLE_ICONS_DIR = BASE_DIR / "exampleData" / "icons"
TARGET_ICONS_DIR = BASE_DIR / "static" / "icons"

EXAMPLE_AVATARS_DIR = BASE_DIR / "exampleData" / "avatars"
TARGET_AVATARS_DIR = BASE_DIR / "static" / "avatars"

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
password_hasher = PasswordHash.recommended()


def confirm_action(warning_text: str) -> bool:
    print(f"\n!ВНИМАНИЕ! {warning_text}")
    answer = input("Вы уверены? (y/n): ").strip().lower()
    return answer in ("y", "yes")


def cleanup_copied_icons() -> None:
    if not TARGET_ICONS_DIR.exists():
        return

    default_filename = Path(DEFAULT_ICON_PATH).name
    for icon_file in TARGET_ICONS_DIR.iterdir():
        if icon_file.is_file() and icon_file.name != default_filename:
            icon_file.unlink()


def cleanup_copied_avatars() -> None:
    if not TARGET_AVATARS_DIR.exists():
        return

    default_filename = Path(DEFAULT_AVATAR_PATH).name
    for avatar_file in TARGET_AVATARS_DIR.iterdir():
        if avatar_file.is_file() and avatar_file.name != default_filename:
            avatar_file.unlink()


def delete_database_files() -> None:
    engine.dispose()
    db_file = Path(DB_PATH)
    if db_file.exists():
        db_file.unlink()
    cleanup_copied_icons()
    cleanup_copied_avatars()


def recreate_database() -> None:
    delete_database_files()
    Base.metadata.create_all(engine)


def resolve_and_copy_icon(icon_name: str | None) -> str:
    if not icon_name:
        return DEFAULT_ICON_PATH

    filename = Path(icon_name).name
    src_path = EXAMPLE_ICONS_DIR / filename

    if not src_path.exists():
        print(f"Иконка '{filename}' не найдена")
        return DEFAULT_ICON_PATH

    TARGET_ICONS_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_path, TARGET_ICONS_DIR / filename)
    return f"static/icons/{filename}"


def resolve_and_copy_avatar(avatar_name: str | None) -> str:
    if not avatar_name:
        return DEFAULT_AVATAR_PATH

    filename = Path(avatar_name).name
    src_path = EXAMPLE_AVATARS_DIR / filename

    if not src_path.exists():
        print(f"Аватарка '{filename}' не найдена")
        return DEFAULT_AVATAR_PATH

    TARGET_AVATARS_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_path, TARGET_AVATARS_DIR / filename)
    return f"static/avatars/{filename}"


def seed_messages(session: Session) -> None:
    for msg in MESSAGES_DATA:
        session.add(Message(id=msg["id"], head=msg["head"], body=msg["body"]))


def seed_admin(session: Session) -> None:
    admin_user = User(
        username="admin",
        password_hash=password_hasher.hash("admin"),
        balance=0,
        is_admin=True,
    )
    admin_user.profile = Profile(
        about="Администратор",
        avatar=DEFAULT_AVATAR_PATH,
    )
    session.add(admin_user)
    print("\nСозданные учетные записи:")
    print("[ADMIN] Логин: admin | Пароль: admin")


def seed_project_data(session: Session) -> None:
    for grp in GROUPS_DATA:
        session.add(Group(id=grp["id"], name=grp["name"]))

    for cls in ITEM_CLASSES_DATA:
        session.add(
            ItemClass(
                id=cls["id"],
                name=cls["name"],
                group_id=cls.get("group_id"),
            )
        )

    for rar in RARITIES_DATA:
        validated_rarity = RarityCreate(
            name=rar["name"],
            color=rar.get("color", DEFAULT_COLOR),
            weight=rar.get("weight", DEFAULT_WEIGHT),
        )
        session.add(
            Rarity(
                id=rar["id"],
                name=validated_rarity.name,
                color=validated_rarity.color,
                weight=validated_rarity.weight,
            )
        )

    for item in ITEMS_DATA:
        validated_item = ItemCreate(
            item_type=item.get("item_type", ItemType.REGULAR),
            name=item["name"],
            rarity_id=item["rarity_id"],
            item_class_id=item["item_class_id"],
            description=item.get("description"),
            properties=item.get("properties") or {},
        )

        is_usable = validated_item.item_type != ItemType.REGULAR

        item_kwargs = {
            "item_type": validated_item.item_type,
            "name": validated_item.name,
            "rarity_id": validated_item.rarity_id,
            "item_class_id": validated_item.item_class_id,
            "is_usable": is_usable,
            "description": validated_item.description,
            "properties": validated_item.properties or {},
            "icon": resolve_and_copy_icon(item.get("icon")),
        }
        if item.get("id"):
            item_kwargs["id"] = item["id"]

        session.add(Item(**item_kwargs))


def seed_bots_and_activity(session: Session) -> None:
    # Проверка наличия базовых данных
    groups_count = session.scalar(select(func.count(Group.id))) or 0
    classes_count = session.scalar(select(func.count(ItemClass.id))) or 0
    rarities_count = session.scalar(select(func.count(Rarity.id))) or 0
    items_count = session.scalar(select(func.count(Item.id))) or 0

    if not all([groups_count > 0, classes_count > 0, rarities_count > 0, items_count > 0]):
        print(
            "\nОтсутствуют базовые данные в одной из таблиц groups, item_classes, rarities или items. Создание ботов пропущено"
        )
        return

    regular_items = session.scalars(
        select(Item).where(Item.item_type == ItemType.REGULAR)
    ).all()

    if not regular_items:
        print(
            "\nВ базе данных нет предметов типа regular. Создание ботов пропущено"
        )
        return
    
    created_bots: list[User] = []
    for bot_info in BOTS_DATA:
        bot_user = User(
            username=bot_info["username"],
            password_hash=password_hasher.hash(bot_info["password"]),
            balance=random.randrange(100_000, 2_401_000, 1000),
            is_admin=False,
        )
        bot_user.profile = Profile(
            about=bot_info["about"],
            avatar=resolve_and_copy_avatar(bot_info.get("avatar")),
        )
        session.add(bot_user)
        created_bots.append(bot_user)
    session.flush()
    now = datetime.now()

    for bot in created_bots:
        #Добавление от 4 до 9 предметов типа regular в инвентарь
        inv_count = random.randint(4, 9)
        inv_map: dict[str, Inventory] = {}

        for _ in range(inv_count):
            chosen_item = random.choice(regular_items)
            if chosen_item.id in inv_map:
                inv_map[chosen_item.id].quantity += 1
            else:
                inv_entry = Inventory(
                    user_id=bot.id,
                    item_id=chosen_item.id,
                    is_transferable=True,
                    quantity=1,
                )
                session.add(inv_entry)
                inv_map[chosen_item.id] = inv_entry

        #Создание от 1 до 6 активных лотов от каждого бота
        lots_count = random.randint(1, 6)
        other_bots = [b for b in created_bots if b.id != bot.id]

        for _ in range(lots_count):
            lot_item = random.choice(regular_items)
            buyout_price = random.randrange(80_000, 1_801_000, 1000)
            bid_price = random.randrange(50_000, buyout_price - 20_000 + 1000, 1000)
            end_date = now + timedelta(hours=random.randint(2, 24))

            #С вероятностью 50% на лот уже кто-то из других ботов сделал ставку
            bidder_id = random.choice(other_bots).id if (other_bots and random.random() < 0.5) else None

            session.add(
                Lot(
                    item_id=lot_item.id,
                    seller_id=bot.id,
                    bidder_id=bidder_id,
                    status=LotStatus.ACTIVE,
                    date=end_date,
                    bid_price=bid_price,
                    buyout_price=buyout_price,
                )
            )

        #Создание от 24 до 56 записей в истории торговли между ботами
        history_count = random.randint(24, 56)
        for _ in range(history_count):
            hist_item = random.choice(regular_items)
            buyer = random.choice(other_bots) if other_bots else bot
            deal_amount = random.randrange(50_000, 1_801_000, 1000)
            deal_date = now - timedelta(hours=random.randint(1, 72))

            session.add(
                History(
                    item_id=hist_item.id,
                    seller_id=bot.id,
                    buyer_id=buyer.id,
                    date=deal_date,
                    amount=deal_amount,
                )
            )

    for bot_info in BOTS_DATA:
        print(f"[BOT]   Логин: {bot_info['username']} | Пароль: {bot_info['password']}")


def init_minimal() -> None:
    if not confirm_action(f"База данных '{DB_PATH}' будет перезаписана без возможности восстановления!"):
        print("Операция отменена")
        return

    recreate_database()
    with Session(engine) as session:
        seed_messages(session)
        seed_admin(session)
        session.commit()
    print("База данных перезаписана и готова к работе")


def init_full_project() -> None:
    if not confirm_action(f"База данных '{DB_PATH}' будет перезаписана без возможности восстановления!"):
        print("Операция отменена")
        return

    try:
        recreate_database()
        with Session(engine) as session:
            seed_messages(session)
            seed_admin(session)
            seed_project_data(session)
            session.commit()
        print("База данных перезаписана и готова к работе!")
    except Exception as e:
        print(f"Ошибка при заполнении данных: {e}")


def init_project_with_bots() -> None:
    if not confirm_action(f"База данных '{DB_PATH}' будет перезаписана без возможности восстановления!"):
        print("Операция отменена")
        return

    try:
        recreate_database()
        with Session(engine) as session:
            seed_messages(session)
            seed_admin(session)
            seed_project_data(session)
            session.flush()
            seed_bots_and_activity(session)
            session.commit()
        print("База данных перезаписана и готова к работе")
    except Exception as e:
        print(f"Ошибка при заполнении данных: {e}")


def grant_admin() -> None:
    if not Path(DB_PATH).exists():
        print("Файл базы данных не найден")
        return

    with Session(engine) as session:
        users = session.execute(select(User.id, User.username, User.is_admin)).all()
        if not users:
            print("В базе данных нет ни одного пользователя")
            return

        print("\nСписок пользователей:")
        print("-" * 55)
        for idx, (user_id, username, is_admin) in enumerate(users, start=1):
            role = "ADMIN" if is_admin else "user"
            print(f"{idx}. [{role}] {username} (id: {user_id})")
        print("-" * 55)

        choice = input("Введите номер пользователя для выдачи прав администратора (0 - отмена): ").strip()
        if choice == "0":
            print("Операция отменена")
            return

        if not choice.isdigit() or not (1 <= int(choice) <= len(users)):
            print("Некорректный номер пользователя")
            return

        selected_id, selected_username, already_admin = users[int(choice) - 1]
        if already_admin:
            print(f"Пользователь {selected_username} уже является администратором")
            return

        user_obj = session.get(User, selected_id)
        if user_obj:
            user_obj.is_admin = True
            session.commit()
            print(f"Пользователю {selected_username} выданы права администратора")


def remove_database() -> None:
    if not confirm_action(f"База данных '{DB_PATH}' и все связанные файлы будут безвозвратно удалены"):
        print("Операция отменена")
        return

    delete_database_files()
    print("База данных удалена")


def main() -> None:
    while True:
        print("\n")
        print("УПРАВЛЕНИЕ БАЗОЙ ДАННЫХ\n")
        print("1. Минимально необходимые данные для работы")
        print("2. Заполнение БД по теме проекта")
        print("3. Заполнение БД по теме проекта + тестовые боты")
        print("4. Выдать права администратора")
        print("5. Удалить БД")
        print("0. Выход")
        print("\n")

        choice = input("Выберите пункт: ").strip()
        if choice == "1":
            init_minimal()
        elif choice == "2":
            init_full_project()
        elif choice == "3":
            init_project_with_bots()
        elif choice == "4":
            grant_admin()
        elif choice == "5":
            remove_database()
        elif choice == "0":
            sys.exit(0)
        else:
            print("Некорректная команда")


if __name__ == "__main__":
    main()
