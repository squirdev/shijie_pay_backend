import random, string, time, shortuuid, datetime, requests, os


# 创建订单号
def create_order_id():

    def has_duplicates(lst):
        return len(lst) != len(set(lst))

    # 定义字符集，包含大小写字母和数字
    characters = string.ascii_uppercase + string.digits

    # 字符集的长度
    charset_length = len(characters)

    stt = time.time()

    # 生成所有可能的5位字符串
    all_possible_strings = []

    def fff():
        c = 0
        for i in range(charset_length):
            for j in range(charset_length):
                for k in range(charset_length):
                    for l in range(charset_length):
                        for m in range(charset_length):
                            for n in range(len(string.digits)):
                                for o in range(len(string.digits)):
                                    # 使用字符集中的字符构建字符串
                                    string1 = characters[i] + characters[j] + characters[k] + characters[l] + \
                                              characters[m] + string.digits[n] + string.digits[o]
                                    # 添加到结果列表中
                                    # if string1 not in all_possible_strings:
                                    # string1 = 'Y' + string1
                                    string1 = 'R' + string1
                                    _data = {
                                        'order_id': string1,
                                        'state': False,
                                        'uuid': shortuuid.uuid(),
                                        'create_time': datetime.datetime.now(),
                                    }
                                    all_possible_strings.append(_data)
                                    if len(all_possible_strings) >= 1000000:
                                        return
                                    c += 1
                                    if c % 1000 == 0:
                                        print('rrr:', c)

    fff()
    random.shuffle(all_possible_strings)
    print('all_possible_strings:', len(all_possible_strings))
    return all_possible_strings

