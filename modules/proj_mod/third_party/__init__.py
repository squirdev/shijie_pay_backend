from constants import COUNTRYS
from .jili_pay import JiLiPayCls
from .Newbayar import NewbayarCls
from .vcpay import vcpayCls
from .jspay import JsPayCls
from .godapay import godapayCls
from .KiliPay import KiliPayCls
from .uxpay import UxPayCls
from .hfpay import HFPayCls
from .colapay import colaPayCls
from .bdpay import bdPayCls
from .unitypay import uniPayCls
from .phppay import PhpPayCls
from .srpay import srPayCls
from .acepay import acepayCls
from .yupay import yuPayCls
from .starpagoPay import starpagoPayCls
from .h88pay import h88PayCls
##################越南三方##################
from .VN.sjfpay import sjfPayCls
from .VN.qrpay import qrPayCls
from .mmkpay import MMKPayCls
from .vn196pay import VN196PayCls
from .vnfafapay import VnFaFaPayCls
from .vcidpay import VCPayIndiaCls
from .vcinpay import VCPayIndonesiaCls


class PayModuleCls:
    JiLiPay = 'JiLiPay'
    Newbayar = 'Newbayar'
    JsPay = 'JsPay'
    godapayPay = 'godapayPay'
    KiliPay = 'KiliPay'
    UxPay = 'UxPay'
    HFPay = 'HFPay'
    colaPay = 'colaPay'
    bdPay = 'bdPay'
    unityPay = 'unityPay'
    PhpPay = 'PhpPay'
    srPay = 'srPay'
    acePay = 'acePay'
    vcPay = 'vcPay'
    yuPay = 'yuPay'
    starpagoPay = 'starpagoPay'
    h88Pay = 'h88Pay'

    sjfPay = 'sjfPay'
    qrPay = 'qrPay'
    MMKPay = 'MMKPay'
    VN196Pay = 'VN196Pay'
    VnFaFaPay = 'VnFaFaPay'
    VCPayIndia = 'VCPayIndia'
    VCPayIndonesia = 'VCPayIndonesia'

    module_arr = (
        JiLiPay, Newbayar, vcPay, JsPay, godapayPay, KiliPay, UxPay, HFPay, colaPay, bdPay, unityPay, PhpPay, srPay, acePay, yuPay, starpagoPay, h88Pay,
        sjfPay, qrPay, MMKPay, VN196Pay, VnFaFaPay, VCPayIndia, VCPayIndonesia,
    )
    module_name = {
        JiLiPay: "吉利三方支付",
        Newbayar: "Newbayar",
        vcPay: "Vcpay",
        JsPay: "JsPay",
        godapayPay: "godapayPay",
        KiliPay: "KiliPay",
        UxPay: "UxPay",
        HFPay: "HFPay",
        colaPay: "colaPay",
        bdPay: "bdPay",
        unityPay: "unityPay",
        PhpPay: "PhpPay",
        srPay: "srPay",
        acePay: "acePay",
        yuPay: "yuPay",
        starpagoPay: "starpagoPay",
        h88Pay: "h88Pay",

        sjfPay: "sjfPay",
        qrPay: "qrPay",
        MMKPay: "MMKPay",
        VN196Pay: "VN196Pay",
        VnFaFaPay: "VnFaFaPay",
        VCPayIndia: "VCPayIndia",
        VCPayIndonesia: "VCPayIndonesia",
    }
    module_countrys = {
        JiLiPay: COUNTRYS.PH,
        Newbayar: COUNTRYS.PH,
        vcPay: COUNTRYS.PH,
        JsPay: COUNTRYS.VN,
        godapayPay: COUNTRYS.PH,
        KiliPay: COUNTRYS.PH,
        UxPay: COUNTRYS.PH,
        HFPay: COUNTRYS.PH,
        colaPay: COUNTRYS.PH,
        bdPay: COUNTRYS.PH,
        unityPay: COUNTRYS.PH,
        PhpPay: COUNTRYS.PH,
        srPay: COUNTRYS.PH,
        acePay: COUNTRYS.PH,
        yuPay: COUNTRYS.PH,
        starpagoPay: COUNTRYS.PH,
        h88Pay: COUNTRYS.PH,

        sjfPay: COUNTRYS.VN,
        qrPay: COUNTRYS.VN,
        MMKPay: COUNTRYS.MM,
        VN196Pay: COUNTRYS.VN,
        VnFaFaPay: COUNTRYS.VN,
        VCPayIndia: COUNTRYS.IN,
        VCPayIndonesia: COUNTRYS.ID,
    }
    module_cls = {
        JiLiPay: JiLiPayCls,
        Newbayar: NewbayarCls,
        vcPay: vcpayCls,
        JsPay: JsPayCls,
        godapayPay: godapayCls,
        KiliPay: KiliPayCls,
        UxPay: UxPayCls,
        HFPay: HFPayCls,
        colaPay: colaPayCls,
        bdPay: bdPayCls,
        unityPay: uniPayCls,
        PhpPay: PhpPayCls,
        srPay: srPayCls,
        acePay: acepayCls,
        yuPay: yuPayCls,
        starpagoPay: starpagoPayCls,
        h88Pay: h88PayCls,

        sjfPay: sjfPayCls,
        qrPay: qrPayCls,
        MMKPay: MMKPayCls,
        VN196Pay: VN196PayCls,
        VnFaFaPay: VnFaFaPayCls,
        VCPayIndia: VCPayIndiaCls,
        VCPayIndonesia: VCPayIndonesiaCls,
    }

