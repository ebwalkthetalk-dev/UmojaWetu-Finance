import os
import sys

# Replace 'umojawetu' with your actual PythonAnywhere username
path = '/home/yourusername/UmojaWetu-Finance'
if path not in sys.path:
    sys.path.append(path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()