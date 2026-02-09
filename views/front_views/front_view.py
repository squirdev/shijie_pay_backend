from . import bp
import datetime
from flask import views, abort, render_template, request
from modules.view_helpres.view_utils import front_risk_control
from models.pay_table import CollectionOrderTable
from constants import COUNTRYS
from common_utils import xtjson



@bp.before_request
def site_front_before_request():
    res = front_risk_control()
    if res:
        return res



class PaySuccessView(views.MethodView):
    add_url_rules = [['/pay/sucess/<string:order_id>', 'pay_success_view']]

    def get(self, order_id):
        order_data = CollectionOrderTable.find_one({'order_id': order_id})
        if not order_data:
            return abort(404)
        context = {
            'callback_url': order_data.get('callback_url'),
            'amount': order_data.get('actual_amount'),
        }
        return render_template('front/pay_success.html', **context)


class TestView(views.MethodView):
    add_url_rules = [['/test/<string:tt>', 'test_view']]

    def get(self, tt):
        pass

    def post(self, tt):
        print(123456)
        print(request.files)
        return xtjson.json_result()

