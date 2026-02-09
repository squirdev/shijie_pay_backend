import os,shortuuid
from flask import views, request, current_app
from common_utils import xtjson
from common_utils.utils_funcs import graph_captcha, checkcap


class UploadApiView(views.MethodView):
    add_url_rules = [['/upload/<string:tt>', 'upload_api_view']]

    def post(self, tt):
        self.project_name = current_app.config.get('PROJECT_NAME')
        self.MAIN_DOMAIN = current_app.config.get('MAIN_DOMAIN')
        self.project_static_folder = os.path.join(current_app.static_folder, self.project_name)

        action = request.get_json().get('action')
        if action == 'uploadImage':
            fileobj = request.files.get('file')
            fname, fext = os.path.splitext(fileobj.filename)
            relatively_path = f'/assets/upload/img/'
            import_folder = self.project_static_folder + relatively_path
            if not os.path.exists(import_folder):
                os.makedirs(import_folder)

            new_filename = shortuuid.uuid()
            fileobj.save(import_folder + new_filename + fext)
            filePath = f'/assets/upload/img/' + new_filename + fext
            return xtjson.json_result(data={'filePath': filePath, 'logoNmae': new_filename + fext})
        return xtjson.json_params_error()



class DocVerifyApIView(views.MethodView):
    add_url_rules = [['/doc/verify', 'DocVerifyApIView']]

    def post(self):
        data_josn = request.get_json()
        action = data_josn.get('action')
        if action == 'getVerificationCode':
            gr = graph_captcha()
            return xtjson.json_result(data={'generate_qrcode': gr})
        if action == 'verifyCode':
            captcha_code = data_josn.get('captcha_code')
            password = data_josn.get('password')
            if not captcha_code.strip():
                return xtjson.json_params_error('请输入验证码!')
            if not password.strip():
                return xtjson.json_params_error('请输入密码!')
            if not checkcap(captcha_code.strip()):
                return xtjson.json_params_error('验证码输入错误！')
            if password.strip() != '112233':
                return xtjson.json_params_error('密码错误！')
            return xtjson.json_result()
        return xtjson.json_params_error()


