from config import Settings


def test_databricks_fields_load_from_kwargs():
    s = Settings(
        _env_file=None,
        databricks_host="https://x.databricks.net",
        databricks_token="tok",
        databricks_vector_search_endpoint="vs",
        databricks_vector_index="c.s.i",
    )
    assert s.databricks_host == "https://x.databricks.net"
    assert s.databricks_token == "tok"
    assert s.databricks_llm_endpoint == "databricks-meta-llama-3-1-70b-instruct"
    assert s.databricks_embedding_endpoint == "databricks-gte-large-en"
    assert s.databricks_vector_search_endpoint == "vs"
    assert s.databricks_vector_index == "c.s.i"


def test_cors_origins_splits():
    s = Settings(_env_file=None, cors_origins_str="http://a,http://b")
    assert s.cors_origins == ["http://a", "http://b"]


def test_validate_requires_host_and_token():
    assert Settings(
        _env_file=None, databricks_host="h", databricks_token="t"
    ).validate_databricks_config() is True
    assert Settings(
        _env_file=None, databricks_host="", databricks_token=""
    ).validate_databricks_config() is False


def test_no_azure_fields():
    s = Settings(_env_file=None)
    assert not hasattr(s, "azure_endpoint")
