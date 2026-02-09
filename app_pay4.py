from proj_pay4.config import PROJ_CONFIG
from create_app import create_app
from flask import request, render_template, jsonify


app = create_app(PROJ_CONFIG)



@app.route('/testApi2', methods=['GET', 'POST'])
def testApi2():
    return 'success'



@app.route('/testApi', methods=['GET', 'POST'])
def testApi():
    print('='*30)
    print()
    print(request.form)
    print(request.data)
    print(request.json)
    print('='*30)
    dd = {
        '1': request.form.to_dict(),
        '2': str(request.form),
    }
    return jsonify(dd)


@app.route('/demo', methods=['GET', 'POST'])
def demo():
    return render_template('front/ggk_pay.html')


if __name__ == '__main__':
    # app.run(port=5055)
    app.run(port=5055, debug=False, use_reloader=False)

