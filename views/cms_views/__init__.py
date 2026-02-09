# -*- coding: utf-8 -*-
from flask import Blueprint
from functools import wraps
from constants import URL_PREFIX

bp = Blueprint('admin', __name__, url_prefix='/'+URL_PREFIX.CMS_PREFIX)


def front_login_required(func):
    @wraps(func)
    def wrapper(*args,**kwargs):
            return func(*args,**kwargs)
    return wrapper
