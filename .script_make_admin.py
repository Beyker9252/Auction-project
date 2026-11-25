import sqlite3
from config import DB_PATH

def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    if not users:
        print("Таблица users пуста!")
        conn.close()
        return

    print("\nНайденные пользователи:")
    print("-" * 60)
    for user in users:
        user_dict = dict(user)
        print(user_dict)
    print("-" * 60)

    target_id = input(
        "\nВставьте ID пользователя: "
    ).strip()

    cursor.execute("UPDATE users SET is_admin = 1 WHERE id = ?", (target_id,))

    if cursor.rowcount == 0 and target_id.isdigit():
        cursor.execute(
            "UPDATE users SET is_admin = 1 WHERE id = ?", (int(target_id),)
        )

    if cursor.rowcount == 0:
        print(f"Пользователь с айди {target_id} не найден")
    else:
        conn.commit()
        print(f"Пользователь {target_id} теперь администратор")

    conn.close()

if __name__ == "__main__":
  main()
