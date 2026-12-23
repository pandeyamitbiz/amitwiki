from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All config comes from environment variables (Cloud Run secrets in production)."""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    # "dev" turns off the admin sign-in check, so it must be asked for. Leaving ENV unset keeps the admin locked.
    env: str = "production"
    admin_origin: str = ""  # e.g. https://admin.yourhub.com, the only site allowed to call the API from a browser
    cf_access_team_domain: str = ""
    cf_access_aud: str = ""
    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = "hub-cdn"
    publish_dir: str = ""  # local testing: publish to this folder instead of R2
    astro_deploy_hook: str = ""
    revenuecat_webhook_secret: str = ""
    jobs_token: str = ""


settings = Settings()
