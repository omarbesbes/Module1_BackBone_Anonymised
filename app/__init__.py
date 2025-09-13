from flask import Flask
from .config import Config
from .models import db
from dotenv import load_dotenv
from werkzeug.middleware.proxy_fix import ProxyFix



def create_app():
    load_dotenv("cle.env", override=True) 

    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialiser la DB (ex. SQLAlchemy)
    db.init_app(app)

    # Importer et enregistrer les routes
    from .routes import main_bp
    app.register_blueprint(main_bp)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    return app