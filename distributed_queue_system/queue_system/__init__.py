import pymysql

# Django's MySQL backend expects a package named MySQLdb.
# PyMySQL provides that interface and is easier to install on Windows.
pymysql.install_as_MySQLdb()
