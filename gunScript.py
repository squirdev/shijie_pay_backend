# 是否开启debug模式
debug = True
# 设置守护进程,将进程交给supervisor管理
daemon = 'false'
# 访问地址
bind = "127.0.0.1:5055"
# 工作模式协程
# worker_class = 'gevent'
# 任务数量
workers = 17
# 多线程threads
threads = 8
# 超时时间
timeout = 120
# 输出日志级别
loglevel = 'error'
# 存放访问日志路径
accesslog = "/www/shijiepay_BE/proj_log/access.log"
# 存放错误日志路径
errorlog = "/www/shijiepay_BE/proj_log/error.log"
# 设置最大并发量
worker_connections = 5000
# 增加 backlog 参数
backlog = 4096
# 自定义访问日志格式
access_log_format = (
    '%(h)s - %({CF-Connecting-IP}i)s - %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s'
)

