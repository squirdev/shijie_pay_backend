# -*- coding:utf-8 -*-
"""
类型：对称性加密算法
种类：AES加密方式有五种：ECB, CBC, CTR, CFB, OFB;其中CBC(相比较最安全)
系统区分：python在win下加密aes需要使用pycryptodomelinux下使用pycrypto
注释：CBC加密需要一个十六位的key(密钥)和一个十六位iv(偏移量)
     ECB加密不需要iv，加密结果不变;
"""
from Crypto.Cipher import AES
from binascii import b2a_hex, a2b_hex


class AES_Script:

    def __init__(self,secret_key,iv=None):
        if len(secret_key) != 16:
            raise ValueError('secret_key is 16 byte!')
        if iv and len(iv) != 16:
            raise ValueError('iv is 16 byte!')
        self.secret_key = secret_key
        self.iv = iv

    def add_to_16(self,text):
        if len(text.encode('utf-8')) % 16:
            add = 16 - (len(text.encode('utf-8')) % 16)
        else:
            add = 0
        text = text + ('\0' * add)
        return text.encode('utf-8')

    def encrypt_CBC(self,text):
        """因为AES加密后的字符串不一定是ascii字符集的，输出保存可能存在问题，所以这里转为16进制字符串"""
        key = self.secret_key.encode('utf-8')
        mode = AES.MODE_CBC
        text = self.add_to_16(text)
        cryptos = AES.new(key, mode, self.iv)
        cipher_text = cryptos.encrypt(text)
        return b2a_hex(cipher_text)

    def decrypt_CBC(self, text):
        """解密后，去掉补足的空格用strip() 去掉,rstrip去掉指定的转义字符"""
        key = self.secret_key.encode('utf-8')
        mode = AES.MODE_CBC
        cryptos = AES.new(key, mode, self.iv)
        plain_text = cryptos.decrypt(a2b_hex(text))
        return bytes.decode(plain_text).rstrip('\0')

    def encrypt_ECB(self,rastext):
        key = self.secret_key.encode('utf-8')
        mode = AES.MODE_ECB
        text = self.add_to_16(rastext)
        cryptos = AES.new(key, mode)
        cipher_text = cryptos.encrypt(text)
        return b2a_hex(cipher_text)

    def decrypt_ECB(self,rastext):
        key = self.secret_key.encode('utf-8')
        mode = AES.MODE_ECB
        cryptor = AES.new(key, mode)
        plain_text = cryptor.decrypt(a2b_hex(rastext))
        return bytes.decode(plain_text).rstrip('\0')

