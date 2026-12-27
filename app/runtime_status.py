from pathlib import Path
import importlib.util

def get_runtime_status(config):
    tensorflow_available = False
    devices = []
    try:
        import tensorflow as tf

        tensorflow_available = True
        devices = [device.name for device in tf.config.list_physical_devices()]
    except (ImportError, RuntimeError):
        pass

    reference_path = config.get("L2_REFERENCE_PATH")
    redis_package_available = importlib.util.find_spec("redis") is not None
    return {
        "tensorflow_available": tensorflow_available,
        "tensorflow_devices": devices,
        "gpu_available": any("GPU" in device.upper() for device in devices),
        "layer1_model_available": bool(config.get("L1_MODEL_PATH") and Path(config["L1_MODEL_PATH"]).exists()),
        "layer2_reference_available": bool(reference_path and Path(reference_path).exists()),
        "wsl_available": False,
        "celery_available": importlib.util.find_spec("celery") is not None,
        "apscheduler_available": importlib.util.find_spec("apscheduler") is not None,
        "redis_package_available": redis_package_available,
        "redis_cache_configured": bool(config.get("REDIS_URL")),
    }
