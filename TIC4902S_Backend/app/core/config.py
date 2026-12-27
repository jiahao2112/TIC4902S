SERVICE_FOLDER = "app/entry_points/"
RUN_COMMAND = ["fastapi", "dev"]
PORT_COMMAND = "--port"

def serviceCommand(filename, port):
    return RUN_COMMAND + [f"{SERVICE_FOLDER}{filename}", PORT_COMMAND, str(port)]

SERVICES = {
    "AIService": {"cmd": serviceCommand("ai.py", 8001)},
    "UserService": {"cmd": serviceCommand("user.py", 8002)},
    "TranslateService": {"cmd": serviceCommand("translate.py", 8003)}
}