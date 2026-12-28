from io import BytesIO

import barcode
import segno
from barcode.writer import SVGWriter
from django.template.loader import render_to_string

from cases.services import branded_pdf


def qr_svg(code):
    out = BytesIO()
    segno.make(code).save(out, kind="svg", xmldecl=False, scale=4)
    return out.getvalue().decode("utf-8")


def barcode_svg(code):
    out = BytesIO()
    code128 = barcode.get("code128", code, writer=SVGWriter())
    code128.write(out, options={"write_text": False, "module_height": 10.0, "quiet_zone": 2.0})
    return out.getvalue().decode("utf-8")


def label_pdf(package, user):
    html = render_to_string(
        "custody_label_paper.html",
        {
            "package": package,
            "case": package.item.case,
            "item": package.item,
            "qr_svg": qr_svg(package.code),
            "barcode_svg": barcode_svg(package.code),
            "user": user,
        },
    )
    return branded_pdf(html)
