"""
CLI入口 - PersonaForge命令行界面

提供所有命令行命令的实现。
"""

import argparse
import os
import sys
import json
from typing import Optional

from . import __version__
from .core.engine import Engine
from .utils.logger import setup_logger, get_logger
from .utils.helpers import validate_file_path


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器。

    Returns:
        配置好的ArgumentParser实例
    """
    parser = argparse.ArgumentParser(
        prog="personaforge",
        description="PersonaForge - 基于LLM的个性化AI聊天分身训练与部署工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  personaforge init                          初始化项目配置
  personaforge import --source wechat --file chat.csv   导入微信聊天记录
  personaforge train --backend openai --model gpt-3.5-turbo  训练分身
  personaforge evaluate                      评估分身质量
  personaforge deploy --platform web         部署到Web
  personaforge chat                          本地交互式对话
  personaforge list                          列出所有分身
        """,
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # init命令
    init_parser = subparsers.add_parser("init", help="初始化项目配置")
    init_parser.add_argument(
        "--config", "-c",
        type=str,
        default="",
        help="配置文件保存路径（默认: ~/.personaforge/config.yaml）",
    )

    # import命令
    import_parser = subparsers.add_parser("import", help="导入聊天记录")
    import_parser.add_argument(
        "--source", "-s",
        type=str,
        required=True,
        choices=["wechat", "telegram", "qq", "whatsapp", "json"],
        help="数据来源类型",
    )
    import_parser.add_argument(
        "--file", "-f",
        type=str,
        required=True,
        help="聊天记录文件路径",
    )
    import_parser.add_argument(
        "--name", "-n",
        type=str,
        default="",
        help="分身名称（默认使用文件名）",
    )
    import_parser.add_argument(
        "--description", "-d",
        type=str,
        default="",
        help="分身描述",
    )
    import_parser.add_argument(
        "--user-name",
        type=str,
        default="user",
        help="用户名称（用于识别user角色）",
    )
    import_parser.add_argument(
        "--assistant-name",
        type=str,
        default="assistant",
        help="助手名称（用于识别assistant角色）",
    )

    # filter命令
    filter_parser = subparsers.add_parser("filter", help="隐私信息过滤")
    filter_parser.add_argument(
        "--persona-id", "-p",
        type=str,
        required=True,
        help="分身ID",
    )
    filter_parser.add_argument(
        "--strict",
        action="store_true",
        help="启用严格模式（启用所有过滤规则）",
    )
    filter_parser.add_argument(
        "--keywords",
        type=str,
        default="",
        help="自定义敏感词（逗号分隔）",
    )

    # train命令
    train_parser = subparsers.add_parser("train", help="训练分身")
    train_parser.add_argument(
        "--persona-id", "-p",
        type=str,
        required=True,
        help="分身ID",
    )
    train_parser.add_argument(
        "--backend", "-b",
        type=str,
        default="",
        choices=["openai", "anthropic", "ollama"],
        help="LLM后端",
    )
    train_parser.add_argument(
        "--model", "-m",
        type=str,
        default="",
        help="模型名称",
    )
    train_parser.add_argument(
        "--epochs", "-e",
        type=int,
        default=1,
        help="训练轮数",
    )
    train_parser.add_argument(
        "--config", "-c",
        type=str,
        default="",
        help="配置文件路径",
    )

    # evaluate命令
    eval_parser = subparsers.add_parser("evaluate", help="评估分身质量")
    eval_parser.add_argument(
        "--persona-id", "-p",
        type=str,
        required=True,
        help="分身ID",
    )
    eval_parser.add_argument(
        "--backend", "-b",
        type=str,
        default="",
        choices=["openai", "anthropic", "ollama"],
        help="评估使用的LLM后端",
    )
    eval_parser.add_argument(
        "--model", "-m",
        type=str,
        default="",
        help="评估使用的模型",
    )
    eval_parser.add_argument(
        "--config", "-c",
        type=str,
        default="",
        help="配置文件路径",
    )

    # deploy命令
    deploy_parser = subparsers.add_parser("deploy", help="部署分身")
    deploy_parser.add_argument(
        "--persona-id", "-p",
        type=str,
        required=True,
        help="分身ID",
    )
    deploy_parser.add_argument(
        "--platform",
        type=str,
        default="web",
        choices=["web", "wechat", "telegram", "qq"],
        help="部署平台",
    )
    deploy_parser.add_argument(
        "--config", "-c",
        type=str,
        default="",
        help="配置文件路径",
    )
    deploy_parser.add_argument(
        "--host",
        type=str,
        default="",
        help="Web服务器地址（仅web平台）",
    )
    deploy_parser.add_argument(
        "--port",
        type=int,
        default=0,
        help="Web服务器端口（仅web平台）",
    )

    # chat命令
    chat_parser = subparsers.add_parser("chat", help="本地交互式对话")
    chat_parser.add_argument(
        "--persona-id", "-p",
        type=str,
        required=True,
        help="分身ID",
    )
    chat_parser.add_argument(
        "--config", "-c",
        type=str,
        default="",
        help="配置文件路径",
    )

    # list命令
    list_parser = subparsers.add_parser("list", help="列出已训练的分身")
    list_parser.add_argument(
        "--config", "-c",
        type=str,
        default="",
        help="配置文件路径",
    )

    # export命令
    export_parser = subparsers.add_parser("export", help="导出分身数据")
    export_parser.add_argument(
        "--persona-id", "-p",
        type=str,
        required=True,
        help="分身ID",
    )
    export_parser.add_argument(
        "--format", "-f",
        type=str,
        default="json",
        choices=["json", "markdown"],
        help="导出格式",
    )
    export_parser.add_argument(
        "--output", "-o",
        type=str,
        default="",
        help="输出文件路径（默认输出到控制台）",
    )

    return parser


def _get_config_path(args) -> Optional[str]:
    """从参数中获取配置文件路径。

    Args:
        args: 命令行参数

    Returns:
        配置文件路径或None
    """
    config_path = getattr(args, "config", None)
    if config_path:
        return os.path.abspath(config_path)

    # 查找默认配置文件
    default_paths = [
        os.path.expanduser("~/.personaforge/config.yaml"),
        "config.yaml",
        "personaforge.yaml",
    ]
    for path in default_paths:
        if os.path.exists(path):
            return path

    return None


def cmd_init(args) -> int:
    """执行init命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    config_path = args.config if args.config else None
    engine = Engine()
    path = engine.init_project(config_path)
    print(f"配置文件已创建: {path}")
    print(f"请编辑配置文件，填入你的API密钥。")
    return 0


def cmd_import(args) -> int:
    """执行import命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    try:
        validate_file_path(args.file, must_exist=True)
    except FileNotFoundError as e:
        print(f"错误: {e}")
        return 1

    engine = Engine(_get_config_path(args))

    try:
        result = engine.import_chat(
            file_path=args.file,
            source=args.source,
            persona_name=args.name,
            persona_desc=args.description,
            user_name=args.user_name,
            assistant_name=args.assistant_name,
        )
        print(f"导入成功!")
        print(f"  分身ID: {result['persona_id']}")
        print(f"  分身名称: {result['persona_name']}")
        print(f"  消息数量: {result['message_count']}")
        print(f"  数据来源: {result['source']}")
        print(f"\n下一步: 运行 'personaforge filter --persona-id {result['persona_id']}' 进行隐私过滤")
        print(f"      或: 运行 'personaforge train --persona-id {result['persona_id']}' 开始训练")
        return 0
    except Exception as e:
        print(f"导入失败: {e}")
        return 1
    finally:
        engine.close()


def cmd_filter(args) -> int:
    """执行filter命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        keywords = []
        if args.keywords:
            keywords = [kw.strip() for kw in args.keywords.split(",") if kw.strip()]

        result = engine.filter_messages(
            persona_id=args.persona_id,
            strict=args.strict,
            custom_keywords=keywords if keywords else None,
        )
        print(result["report"])
        print(f"\n过滤完成: {result['total_detections']}处隐私信息已被替换")
        return 0
    except Exception as e:
        print(f"过滤失败: {e}")
        return 1
    finally:
        engine.close()


def cmd_train(args) -> int:
    """执行train命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        result = engine.train_persona(
            persona_id=args.persona_id,
            backend=args.backend,
            model=args.model,
            epochs=args.epochs,
        )
        print(f"\n训练成功!")
        print(f"  分身ID: {result['persona_id']}")
        print(f"  使用消息数: {result['messages_used']}")
        print(f"  训练耗时: {result['duration']}秒")
        print(f"  Few-shot示例: {len(result['few_shots'])}对")
        print(f"\n下一步: 运行 'personaforge evaluate --persona-id {args.persona_id}' 评估质量")
        print(f"      或: 运行 'personaforge chat --persona-id {args.persona_id}' 开始对话测试")
        return 0
    except Exception as e:
        print(f"训练失败: {e}")
        return 1
    finally:
        engine.close()


def cmd_evaluate(args) -> int:
    """执行evaluate命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        result = engine.evaluate_persona(
            persona_id=args.persona_id,
            backend=args.backend,
            model=args.model,
        )
        print(f"\n评估完成! 评估ID: {result['eval_id']}")
        return 0
    except Exception as e:
        print(f"评估失败: {e}")
        return 1
    finally:
        engine.close()


def cmd_deploy(args) -> int:
    """执行deploy命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        deploy_config = {}
        if args.host:
            deploy_config["host"] = args.host
        if args.port:
            deploy_config["port"] = args.port

        result = engine.deploy_persona(
            persona_id=args.persona_id,
            platform=args.platform,
            deploy_config=deploy_config if deploy_config else None,
        )
        print(f"\n{result['message']}")

        if args.platform == "web":
            print(f"部署ID: {result['deploy_id']}")
            print(f"访问地址: {result['endpoint']}")

            # 阻塞主线程保持服务器运行
            try:
                print("\n按Ctrl+C停止服务器...")
                while True:
                    import time
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n服务器已停止")
                engine.close()

        return 0
    except Exception as e:
        print(f"部署失败: {e}")
        return 1
    finally:
        if args.platform != "web":
            engine.close()


def cmd_chat(args) -> int:
    """执行chat命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        engine.chat_interactive(args.persona_id)
        return 0
    except Exception as e:
        print(f"对话失败: {e}")
        return 1
    finally:
        engine.close()


def cmd_list(args) -> int:
    """执行list命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        personas = engine.list_personas()

        if not personas:
            print("暂无分身。使用 'personaforge import' 导入聊天记录来创建分身。")
            return 0

        print(f"\n{'ID':<30} {'名称':<15} {'状态':<10} {'后端':<12} {'消息数':<8}")
        print("-" * 80)

        for p in personas:
            pid = p.get("id", "")
            name = p.get("name", "")
            status = p.get("status", "")
            backend = p.get("backend", "")
            msg_count = engine.db.get_message_count(pid)

            # 截断过长的ID
            if len(pid) > 28:
                pid = pid[:26] + ".."

            print(f"{pid:<30} {name:<15} {status:<10} {backend:<12} {msg_count:<8}")

        print(f"\n共 {len(personas)} 个分身")
        return 0
    except Exception as e:
        print(f"获取列表失败: {e}")
        return 1
    finally:
        engine.close()


def cmd_export(args) -> int:
    """执行export命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    engine = Engine(_get_config_path(args))

    try:
        content = engine.export_persona(
            persona_id=args.persona_id,
            export_format=args.format,
        )

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"已导出到: {args.output}")
        else:
            print(content)

        return 0
    except Exception as e:
        print(f"导出失败: {e}")
        return 1
    finally:
        engine.close()


def main(argv: Optional[list] = None) -> int:
    """CLI主入口函数。

    Args:
        argv: 命令行参数（为None时使用sys.argv）

    Returns:
        退出码
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # 设置日志
    setup_logger("personaforge", level="INFO")

    # 命令分发
    command_map = {
        "init": cmd_init,
        "import": cmd_import,
        "filter": cmd_filter,
        "train": cmd_train,
        "evaluate": cmd_evaluate,
        "deploy": cmd_deploy,
        "chat": cmd_chat,
        "list": cmd_list,
        "export": cmd_export,
    }

    handler = command_map.get(args.command)
    if handler:
        return handler(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
