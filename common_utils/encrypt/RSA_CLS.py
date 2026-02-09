# -*- coding:utf-8 -*-
import rsa, json
from base64 import b64decode, b64encode
from Crypto import Random
from Crypto.Hash import SHA
from Crypto.PublicKey import RSA
from Crypto.Signature import PKCS1_v1_5 as PKCS1_signature

class RSACLS:
    """
    类型：非对称加密
    安全性：安全性高，运行速度慢，资源消耗高，加密结果变化。
    提示：公钥加密，私钥解密。私钥生成签名，公钥验证签名。
    """

    @classmethod
    def makekeys(cls):
        """privkey: 私钥; pubkey: 公钥"""
        pubkey, privkey = rsa.newkeys(512)
        pubkey = pubkey.save_pkcs1()
        pubkey = pubkey.replace('-----BEGIN RSA PUBLIC KEY-----', '')
        pubkey = pubkey.replace('-----END RSA PUBLIC KEY-----', '')
        pubkey = pubkey.replace('\n', '')
        privkey = privkey.save_pkcs1()
        privkey = privkey.replace('-----BEGIN RSA PRIVATE KEY-----', '')
        privkey = privkey.replace('-----END RSA PRIVATE KEY-----', '')
        privkey = privkey.replace('\n', '')
        return pubkey, privkey

    @classmethod
    def encryption(self, pubkey, msg):
        """
        加密
        :param pubkey: 公钥
        :param meg: 明文
        """
        # if isinstance(msg, unicode):
        #     meg = msg.encode('utf8')
        if isinstance(msg, dict):
            meg = json.dumps(msg)
        encrytor = RSA.importKey(b64decode(pubkey))
        encr_data = encrytor.encrypt(msg, 0)
        return b64encode(encr_data[0])

    @classmethod
    def decryption(self, privkey, secret_word):
        """
        解密
        :param privkey: 私钥
        :param secret_word: 秘文
        """
        decryptor = RSA.importKey(b64decode(privkey))
        decr_data = decryptor.decrypt(b64decode(secret_word))
        return decr_data

    @classmethod
    def create_sign(cls, privkey, data=None):
        """
        生成签名
        :param privkey: 私钥
        :param data: 待签名内容
        """
        # if isinstance(data, unicode):
        #     data = data.encode('utf8')
        if isinstance(data, dict):
            data = json.dumps(data)
        if data:
            digest = SHA.new(data)
        else:
            digest = SHA.new()
        pri_key = RSA.importKey(b64decode(privkey))
        signer = PKCS1_signature.new(pri_key)
        sign = signer.sign(digest)
        return b64encode(sign)

    @classmethod
    def verify(cls, sign, pubkey, data=None):
        """验证签名"""
        # if isinstance(data, unicode):
        #     data = data.encode('utf8')
        if isinstance(data, dict):
            data = json.dumps(data)
        if data:
            digest = SHA.new(data)
        else:
            digest = SHA.new()
        pub_key = RSA.importKey(b64decode(pubkey))
        verifier = PKCS1_signature.new(pub_key)
        results = verifier.verify(digest, b64decode(sign))
        return results


pubkey = 'MEgCQQCf9FM0wE8Pt7fp0BmmsXh0KV19szmlcnR3es35iCeU3k1DD4CGjZ/jDa1cIlPYDLN/K/YOwhaRBVJnZECpYP4FAgMBAAE='
privkey = 'MIIBPQIBAAJBAJ/0UzTATw+3t+nQGaaxeHQpXX2zOaVydHd6zfmIJ5TeTUMPgIaNn+MNrVwiU9gMs38r9g7CFpEFUmdkQKlg/gUCAwEAAQJAKDSIiZThColaUAn/uJeZOFGBb2wSTFTVk4apqVQgvPBFPcOuWdxSDcNDGX1Q/o9o0ML8Se40CoKaVGphwmyOLQIjAKa9akWdWEy6lrtpzjpIfyDiR59LxqSG+WMYHFv7ibhzV38CHwD1lQBkN5q2lakEM9tae4lpOKW6aEakRB/BkqwkDHsCIngob/kS1psUq6MLMG6X5+VOq8aD2PafvgBHU8iFkE238QkCHwC+LO/Lq9+sawMi1QGV9Tq49/wm+V9TD8pDvdB+bgcCIwCIXi2A6OM5MliLAWn6zvyiHMWR5n6OKtV7h6Bu9lxGEAWh'
sign = 'On+F6XrWGJrMygTaJZuYI2BN4vKGh7BQEc4xOJdrkE5CnQsdlSquTkdHkGdQKwpMbtP/EYHhVreAi5IIEDrJhw=='

# print RSACLS().create_sign(privkey)
# print RSACLS().verify(sign, pubkey)

