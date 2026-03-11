import socket

def check_port(host, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        return False

if check_port("127.0.0.1", 8000):
    print("✅ 后端服务正在运行，端口 8000 已开放")
else:
    print("❌ 后端服务未运行，端口 8000 未开放")
    print("\n请手动启动后端服务：")
    print("1. 打开命令行")
    print("2. cd 到项目目录")
    print("3. 运行: python -m uvicorn backend.app.main:app --reload --port 8000")
