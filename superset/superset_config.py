import os

# Superset application security
SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

# Separate PostgreSQL metadata database
SQLALCHEMY_DATABASE_URI = os.environ["SUPERSET_METADATA_URI"]

# Dashboard query limits
ROW_LIMIT = 50000
SQL_MAX_ROW = 50000

# Local development over HTTP only.
# Do not use this setting for a public production deployment.
TALISMAN_ENABLED = False
SESSION_COOKIE_SECURE = False
