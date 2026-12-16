from app import create_app

def test_runtime_endpoint_reports_model_and_reference_state():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        L1_MODEL_PATH = "missing-model.pkl"
        L2_REFERENCE_PATH = "missing-references.pkl"

    response = create_app(TestConfig).test_client().get("/runtime")
    data = response.get_json()

    assert response.status_code == 200
    assert data["layer1_model_available"] is False
    assert data["layer2_reference_available"] is False
    assert "tensorflow_available" in data
    assert "celery_available" in data
    assert "apscheduler_available" in data