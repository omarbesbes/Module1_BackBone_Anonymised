import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'votre_clef_secrete')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://xxxx:xxxxx@172.17.0.1:3306/base'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAIL_RECEVANT_NOTIF = "xxxxxxx@gmail.com"
    MAIL_ENVOYANT_NOTIF = "xxxxxxx@gmail.com"

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'documents')

    # ... autres configs Drive (folder IDs, etc.)
