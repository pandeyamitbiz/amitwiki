"""The API's own tests run with the sign-in check off; test_auth.py turns it back on."""
import os

os.environ["ENV"] = "dev"
os.environ["CF_ACCESS_AUD"] = ""
os.environ["DATABASE_URL"] = ""
