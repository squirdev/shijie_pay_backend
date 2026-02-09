import os
import time
import datetime

while True:
    print(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'mongod to...')
    cmd = 'ss -tnl'
    text = os.popen(cmd).read()
    if '0.0.0.0:26010' not in text:
        print(':26010 not!')
    if '0.0.0.0:26020' not in text:
        print(':26020 not!')
    if '0.0.0.0:26030' not in text:
        print(':26030 not!')
    time.sleep(5)


# while True:
#     print(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'mongod to...')
#     cmd = 'ss -tnl'
#     text = os.popen(cmd).read()
#     if '0.0.0.0:29019' not in text:
#         print(':29019 not!')
#     time.sleep(5)
