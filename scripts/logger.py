import logging

logger = logging.getLogger("scancestry")

# Default level; each script overrides this after argparse via
# `log.setLevel(args.log_level)` so the user's --log-level choice wins.
logger.setLevel(logging.INFO)

# Prevent logs from going to the root logger
# This stops duplicate messages from the basicConfig.
logger.propagate = False

# Pad the whole `[LEVEL]` block so the `:` aligns but the `]` sits flush
# against the level name (max width is [WARNING] = 9 chars).
class LevelBracketFormatter(logging.Formatter):
    def format(self, record):
        record.levelbracket = f"[{record.levelname}]".ljust(9)
        return super().format(record)


formatter = LevelBracketFormatter(
    fmt="%(asctime)s %(name)s %(levelbracket)s : %(message)s",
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