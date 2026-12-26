from io import BytesIO

import barcode
import pytest
import segno
from weasyprint import HTML


@pytest.mark.django_db
def test_status(client):
    assert client.get("/health/").content == b"Ready"
    assert client.get("/").url == "/login/?next=/"
    assert client.get("/admin/").status_code == 302


def test_document_libraries():
    assert HTML(string="<p>Test</p>").write_pdf().startswith(b"%PDF")
    for code in (segno.make("test"), barcode.get("code128", "test")):
        output = BytesIO()
        if isinstance(code, segno.QRCode):
            code.save(output, kind="svg")
        else:
            code.write(output)
        assert b"<svg" in output.getvalue()
