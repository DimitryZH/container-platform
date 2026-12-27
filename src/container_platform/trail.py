"""Reviewed Trail Supply settings, separate from the historical Online Shop profile."""

PROFILE = "aml-trail-supply-compose-v1"
REDIS_REPOSITORY = "docker.io/dmitryzhuravlev/online-shop-redis-cart"
REDIS_MANIFEST = "sha256:1cf73a2f04808e55a8bd2f5706c2aa0ebb0f71938f93deb7af79f48311cd5cb9"
REDIS_CONFIG = "sha256:98c6ca8f397f86e469be752c3e7ed5eb8b17f2479840cb69a2e413037038e9f4"
REDIS_SETTINGS = {
    "user": "1000:1000", "read_only": True, "cap_drop": ["ALL"],
    "security_opt": ["no-new-privileges:true"],
    "tmpfs": ["/data:rw,noexec,nosuid,nodev,uid=1000,gid=1000,mode=0700,size=268435456"],
    "command": ["redis-server", "--save", "", "--appendonly", "no"],
    "cpus": 0.125, "mem_limit": "256m", "stop_grace_period": "15s",
    "healthcheck": {"test": ["CMD", "redis-cli", "ping"], "interval": "2s", "timeout": "2s", "retries": 15},
}


def expected_configs(index):
    return {**{r["componentId"]: r["image"]["configDigest"] for r in index["results"]}, "redis-cart": REDIS_CONFIG}
