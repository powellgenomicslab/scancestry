import logging

logger = logging.getLogger("scancestry")

# Default level; each script overrides this after argparse via
# `log.setLevel(args.log_level)` so the user's --log-level choice wins.
logger.setLevel(logging.INFO)

# Prevent logs from going to the root logger
# This stops duplicate messages from the basicConfig.
logger.propagate = False

# set log formatting. Each log will start with the date, time, log level, script name where the message was called, and the line 
formatter = logging.Formatter(
    fmt="%(asctime)s %(name)s [%(levelname)s] : %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# create logging handler 
console_handler = logging.StreamHandler()

# set formatter and add handler 
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

if __name__ == "__main__":
    # TESTING
    logger.info("This message will use the new, detailed format.")
    logger.debug("debug message")
    logger.error("error_message")
    logger.warning("error_message")