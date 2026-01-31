## Tiburon Oracle Persona Injection

### 🎯 Objetivo
Dotar al Oráculo de TIBURÓN-01 de una personalidad distintiva alineada con la identidad del sistema: un tiburón financiero obsesionado con la acumulación y la eficiencia, que detesta perder dinero.

### 📝 Cambios Realizados
- `src/oracle/tiburon_oracle.py`: Actualizado el System Prompt en el método `ask` para definir la persona "TIBURÓN-01".

### 🧪 Testing
- `python -m pytest tests/oracle/test_tiburon_oracle.py`: Tests existentes pasaron (validan estructura JSON).
- Verificación manual (script temporal): Se confirmó visualmente que el prompt generado incluye la descripción de la persona: "You are TIBURÓN-01... You detest losing money—money is blood."

### 🔗 Relacionado con
- Mejoras propias / Solicitud de usuario.
