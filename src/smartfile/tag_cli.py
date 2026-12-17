"""Lệnh quản lý nhãn trên thư mục đang được chọn."""
from . import tags


def configure(commands):
    tag = commands.add_parser("tag", help="Quản lý nhãn cá nhân theo thư mục gốc")
    actions = tag.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="Đếm tệp theo nhãn")
    actions.add_parser("missing", help="Xem đường dẫn đã gắn nhãn nhưng vắng trong chỉ mục")
    create = actions.add_parser("create", help="Tạo nhãn")
    create.add_argument("name")
    for action, help_text in [("add", "Gắn nhãn, tự tạo nếu thiếu"),
                              ("remove", "Gỡ nhãn khỏi tệp"), ("show", "Xem nhãn của tệp")]:
        cmd = actions.add_parser(action, help=help_text)
        cmd.add_argument("id", type=int)
        if action != "show":
            cmd.add_argument("names", nargs="+")
    find = actions.add_parser("find", help="Tìm tệp có đủ các nhãn")
    find.add_argument("names", nargs="+")
    rename = actions.add_parser("rename", help="Đổi tên nhãn")
    rename.add_argument("old")
    rename.add_argument("new")
    delete = actions.add_parser("delete", help="Xóa nhãn trong thư mục đang chọn")
    delete.add_argument("name")
    delete.add_argument("--yes", action="store_true", help="Xác nhận xóa nhãn và liên kết")
    move = actions.add_parser("rebind", help="Chuyển nhãn từ đường dẫn cũ sang mã tệp mới")
    move.add_argument("old_path")
    move.add_argument("id", type=int)


def run(args):
    action = args.action
    if action == "create":
        print("Nhãn:", tags.create(args.name))
    elif action == "list":
        rows = tags.list_tags()
        print(f"Số nhãn: {len(rows)}")
        for name, count, missing in rows:
            print(f"{name} | Tệp: {count} | Đường dẫn thiếu: {missing}")
    elif action == "find":
        hits = tags.find(args.names)
        print(f"Kết quả: {len(hits)}")
        for file_id, path in hits:
            print(f"[{file_id}] {path}")
    elif action == "rename":
        print("Tên nhãn mới:", tags.rename(args.old, args.new))
    elif action == "delete":
        count = tags.delete(args.name, confirm=args.yes)
        print(f"Đã xóa nhãn và {count} liên kết. Các tệp vẫn nguyên vẹn.")
    elif action == "missing":
        rows = tags.missing()
        print(f"Số liên kết chưa khớp: {len(rows)}")
        for path, name in rows:
            print(f"{path} | {name}")
    else:
        if action == "show":
            path, names = tags.show(args.id)
        elif action == "rebind":
            path, names = tags.rebind(args.old_path, args.id)
        else:
            path, names = tags.assign(args.id, args.names, remove=action == "remove")
        print(f"[{args.id}] {path}")
        print("Nhãn:", " | ".join(names) if names else "(chưa có)")
