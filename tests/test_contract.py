import schemathesis

from main import app

schema = schemathesis.from_asgi(app, base_url="http://testserver")


@schema.parametrize()
def test_openapi_contract(case):
    response = case.call_asgi()
    case.validate_response()
    assert response.status_code < 500
