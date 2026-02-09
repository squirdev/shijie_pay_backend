import click, base64, os
from . import mainFunc
from flask import current_app
from models.cms_user import CmsUserTable
from models.site_table import SiteConfigTable
from constants import CMS_PERMISSION_ALL, ROlE_ALL
from common_utils.lqredis import SiteRedis



# 添加管理员用户
@mainFunc.command(name="init_admin")
@click.option('--account', '-t')
@click.option('--password', '-p')
def init_admin(account, password):
    """ 初始化admin用户 """
    if not account.strip():
        return '请输入登录账户!'
    if not password.strip():
        return '请输入登录密码!'
    user_data = {
        'account': account.strip(),
        'password': CmsUserTable.encry_password(password.strip()),
        'username': 'Root管理员',
        'statu': True,
        '_current_login': '',
        'role_code': ROlE_ALL.SUPER_ADMIN,
    }
    _uid = CmsUserTable.insert_one(user_data)
    print('%s: 用户添加成功! UUID：%s'%(account,_uid))
    return '%s: 用户添加成功!'%account


# 初始化项目字段索引
@mainFunc.command(name="init_index")
def init_index():
    """创建索引"""
    from common_utils.mongodb.mongo_model import dbModel
    for MCLS in dbModel.__subclasses__():
        print(getattr(MCLS, '__tablename__'))
        if not hasattr(MCLS, '__tablename__') or not getattr(MCLS, '__tablename__'):
            continue
        indexs = MCLS.index_information()
        for k, v in MCLS.fields().items():
            if not hasattr(v, 'is_index'):
                continue
            if not getattr(v, 'is_index'):
                continue
            if not indexs.get('%s_1' % k) and v.is_index:
                print('k:', k)
                if v.unique:
                    print(k, MCLS.create_index(k, unique=True))
                else:
                    print(k, MCLS.create_index(k))
        default_k = ['uuid', 'create_time']
        for k in default_k:
            if not indexs.get('%s_1' % k):
                print(k, MCLS.create_index(k))


# 更新项目主键
@mainFunc.command(name="update_primary_key")
def update_primary_key():
    """更细项目字段主键"""
    PROJECT_NAME = current_app.config.get('PROJECT_NAME')
    MONGODB_DB = current_app.config.get('MONGODB_DB')
    print('更新项目字段主键KEY')
    for _k in SiteRedis.get_keys():
        _k = _k.decode()
        if PROJECT_NAME in _k and '_field' in _k:
            SiteRedis.dele(_k)
    from common_utils.mongodb.mongo_model import dbModel
    for MCLS in dbModel.__subclasses__():
        if not hasattr(MCLS, '__tablename__') or not getattr(MCLS, '__tablename__'):
            continue
        table_name = getattr(MCLS, '__tablename__')
        for db_field, v_Cls in MCLS.fields().items():
            if not hasattr(v_Cls, 'field_type'):
                continue
            if v_Cls.primary_key:
                v_dict = MCLS.find_one({}, sort=[[db_field, -1]])
                if v_dict:
                    kk_v = v_dict.get(db_field) or 0
                    _redis_check_key = '%s_%s_%s_%s_field' % (PROJECT_NAME, MONGODB_DB, table_name, db_field)
                    SiteRedis.set(_redis_check_key, kk_v)
                    print(table_name, db_field, kk_v)
    print('项目字段主键KEY更新完毕！')


# 更新项目密钥
@mainFunc.command(name="update_secret_key")
def update_secret_key():
    PROJECT_NAME = current_app.config.get('PROJECT_NAME')
    site_data = CmsUserTable.find_one({'project_name': PROJECT_NAME}) or {}
    new_secret_key = base64.b64encode(os.urandom(66)).decode()
    site_data['secret_key'] = new_secret_key
    SiteConfigTable.save(site_data)
    print('success!')




