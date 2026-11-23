bind = "0.0.0.0:8000"
workers = 8
forwarded_allow_ips = "*"
worker_class = "asyncio"
accesslog = "-"
errorlog = "-"
timeout = 300
keep_alive = 60
