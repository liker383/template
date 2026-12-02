bind = "127.0.0.1:8000"
workers = 1
forwarded_allow_ips = "*"
worker_class = "asyncio"
accesslog = "-"
errorlog = "-"
timeout = 300
keep_alive = 60
