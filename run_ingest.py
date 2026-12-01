import asyncio
from app.services.sync_service import sync_if_changed


async def main():
    # 命令行手动执行：强制完整同步一次，忽略指纹
    result = await sync_if_changed(force=True)
    print(f"同步结束，状态: {result}")


if __name__ == "__main__":
    asyncio.run(main())
