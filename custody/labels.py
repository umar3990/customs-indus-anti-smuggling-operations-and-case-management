from io import BytesIO
from itertools import groupby

import barcode
import segno
from django.template.loader import render_to_string

from cases.services import branded_pdf


def qr_svg(code):
    out = BytesIO()
    segno.make_qr(code).save(out, kind="svg", xmldecl=False, omitsize=True, light="white")
    return out.getvalue().decode("utf-8")


def barcode_svg(code):
    # Preserve module proportions and quiet zones when CSS scales the vector.
    (pattern,) = barcode.get("code128", code).build()
    quiet_zone = 12
    width = len(pattern) + 2 * quiet_zone
    x = quiet_zone
    bars = []
    for bit, run in groupby(pattern):
        length = sum(1 for _ in run)
        if bit == "1":
            bars.append(f"M{x} 0h{length}v32h-{length}z")
        x += length
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 32">'
        '<rect width="100%" height="100%" fill="white"/>'
        f'<path fill="black" d="{"".join(bars)}"/></svg>'
    )


def label_pdf(package, user, package_url):
    html = render_to_string(
        "custody_label_paper.html",
        {
            "package": package,
            "case": package.item.case,
            "item": package.item,
            "qr_svg": qr_svg(package_url),
            "barcode_svg": barcode_svg(package.code),
            "user": user,
        },
    )
    return branded_pdf(html)
