import sys
sys.path.append('/www/shijiepay_BE')
import time
from create_app import create_app
from proj_pay4.config import PROJ_CONFIG


def main():
    app = create_app(PROJ_CONFIG)
    from modules.proj_mod.worker.tasks import init_scheduler
    init_scheduler(app)

    # 关键：进程必须常驻
    while True:
        time.sleep(60)

if __name__ == '__main__':
    main()
