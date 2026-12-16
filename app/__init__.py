from pathlib import Path

from flask import Flask, render_template
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_sqlalchemy import SQLAlchemy

from app.config import Config


db = SQLAlchemy()


def create_app(config_class=Config):
    project_root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(project_root / "dashboard" / "templates"),
        static_folder=str(project_root / "dashboard" / "static"),
    )
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    app_limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[app.config.get("RATELIMIT_DEFAULT", "60 per minute")],
        storage_uri=app.config.get("RATELIMIT_STORAGE_URI", "memory://"),
    )
    app_limiter.init_app(app)

    from app.api.routes import api

    app.register_blueprint(api)

    model_path_value = app.config.get("L1_MODEL_PATH")
    model_path = Path(model_path_value) if model_path_value else None
    if model_path and model_path.exists():
        from app.api import routes
        from app.layers.layer1_xgboost.classifier import URLClassifier

        routes.decision_engine.classifier = URLClassifier.load(model_path)

    reference_path_value = app.config.get("L2_REFERENCE_PATH")
    reference_path = Path(reference_path_value) if reference_path_value else None
    if reference_path and reference_path.exists():
        from app.api import routes
        from app.layers.layer2_cnn.visual_similarity import build_visual_analyser

        routes.decision_engine.visual_analyser = build_visual_analyser(reference_path)

    @app.get("/")
    def dashboard():
        return render_template("index.html")

    with app.app_context():
        from app.layers.layer3_db import models

        db.create_all()

    return app