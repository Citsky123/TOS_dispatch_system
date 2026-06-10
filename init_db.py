"""
数据库初始化脚本：创建数据库 + 建表 + 导入种子数据
用法: python init_db.py
"""
import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# 配置
DB_HOST = "localhost"
DB_PORT = 5432
DB_USER = "postgres"
DB_PASSWORD = "123456"
DB_NAME = "dispatch_db"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_SQL = os.path.join(BASE_DIR, "sql", "schema.sql")
SEED_SQL = os.path.join(BASE_DIR, "seeds", "seed_data.sql")


def create_database():
    """创建数据库（如果不存在）"""
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database="postgres")
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
    if cur.fetchone():
        print(f"[INFO] 数据库 '{DB_NAME}' 已存在，跳过创建")
    else:
        cur.execute(f'CREATE DATABASE {DB_NAME}')
        print(f"[OK] 数据库 '{DB_NAME}' 创建成功")
    cur.close()
    conn.close()


def execute_sql_file(database, sql_file, description):
    """在指定数据库中执行 SQL 文件"""
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=database)
    cur = conn.cursor()
    with open(sql_file, "r", encoding="utf-8") as f:
        sql = f.read()
    cur.execute(sql)
    conn.commit()
    cur.close()
    conn.close()
    print(f"[OK] {description} 执行完成")


def main():
    try:
        # 1. 创建数据库
        create_database()

        # 2. 建表
        execute_sql_file(DB_NAME, SCHEMA_SQL, "建表 (schema.sql)")

        # 3. 导入种子数据
        execute_sql_file(DB_NAME, SEED_SQL, "种子数据 (seed_data.sql)")

        print("\n[OK] 数据库初始化全部完成！")
        print(f"   连接信息: postgresql://{DB_USER}:****@{DB_HOST}:{DB_PORT}/{DB_NAME}")

    except psycopg2.OperationalError as e:
        print(f"\n[ERROR] 数据库连接失败: {e}")
        print("  请确认 PostgreSQL 服务已启动，且用户名/密码正确。")
        print(f"  当前配置: {DB_USER}@{DB_HOST}:{DB_PORT}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] 初始化失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
