from .panic_reversion import PanicReversionStrategy
# A medida que se añadan más estrategias, se importarán y añadirán aquí.

STRATEGY_MAP = {
    "PanicReversionStrategy": PanicReversionStrategy
}
