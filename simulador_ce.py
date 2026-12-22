#  El reparto es proporcional al consumo: todos los usuarios quedan con la
#  MISMA cobertura (índice de distribución = 1), salvo los que chocan contra
#  su techo. Al entrar un usuario nuevo se recalculan TODOS los PDE.


# =========================================================
# 1. PARÁMETROS DE LA PLANTA
# =========================================================

GENERACION_ANUAL_KWH = 1_800_000.0

GENERACION_MENSUAL_KWH = GENERACION_ANUAL_KWH / 12


# =========================================================
# 2. PARÁMETROS REGULATORIOS
# =========================================================

PDE_MAXIMO_LEGAL = 0.099


# =========================================================
# 3. PARÁMETROS TARIFARIOS
# =========================================================

CONTRIBUCION = 0.20

TIPO1_EXENTO_DE_CONTRIBUCION = True

#   Alumbrado público: es un impuesto municipal y cada municipio fija el suyo
#   (en Cúcuta, 13 % de lo que factura el comercializador por energía). Por eso
#   no hay un valor aquí: el porcentaje lo escribe el asesor en la página, y
#   si el cliente no lo paga, vale 0 y todo da igual que sin alumbrado.
#   Los kWh que cubre la comunidad ya no pagan alumbrado, pero el comercializador
#   sigue facturando el Cv por ellos. Esta variable dice si ese Cv también paga
#   alumbrado. True es lo conservador: el ahorro sale un poco MENOR.
ALUMBRADO_SOBRE_CV = True

#   Descuento sobre el CU con el que se calcula TODO el ahorro. Es fijo: en la
#   página ya no se puede cambiar. El precio del kWh de la comunidad no se
#   escribe aparte, sale de aquí (ver sección 6):
#       precio = CU x (1 - DESCUENTO_CU) - Cv
DESCUENTO_CU = 0.10

#   Rango de descuento que se le MUESTRA al cliente, en la página y en el PDF.
#   Con DESCUENTO_CU = 10 % el descuento real por kWh da justo 10 % si el
#   cliente no paga contribución y 25 % si la paga, sea cual sea el CU o el Cv.
#   Si se cambia DESCUENTO_CU, hay que revisar que este rango siga cuadrando.
#   Si además paga alumbrado público, el descuento real sube por encima de este
#   rango (con 13 % de alumbrado y contribución, ~31 %). Por eso el texto que
#   ve el cliente añade que puede ser más si paga alumbrado público.
RANGO_DESCUENTO_MIN = 0.10
RANGO_DESCUENTO_MAX = 0.25


# =========================================================
# 4. PARÁMETROS DE DIMENSIONAMIENTO
# =========================================================

#   RESTRICCIÓN DURA : Σ PDE = 100 % y cada PDE < 10 %.  No es negociable.
#   OBJETIVO         : que todos los miembros ahorren.
#   CRITERIO         : repartir proporcional al consumo, con la MISMA cobertura
#                      para todos (índice de distribución = 1).

TOPE_CONSUMO = 0.80

#   Segmento objetivo: empresas, no hogares (RN-011). Por debajo de esto la
#   herramienta no cotiza.
CONSUMO_MINIMO_KWH = 3000.0


# =========================================================
# 5. PARÁMETROS DE PROYECCIÓN
# =========================================================

INFLACION_RED_ANUAL = 0.05
INFLACION_CE_ANUAL = 0.05


# =========================================================
# 6. EL PRECIO
# =========================================================

#   El precio no se escribe: se acuerda como un DESCUENTO sobre el CU
#   asignado, y de ahí sale. Es la misma fórmula del Excel del socio
#   (celda D10):
#
#       precio = CU x (1 - descuento) - Cv
#
#   Con CU 915 y Cv 130:  5 % -> $739,25   ·   10 % -> $693,50
#
#   La página calcula siempre con DESCUENTO_CU (sección 3). La función recibe
#   el descuento como dato para poder probar otros valores sin tocar nada.


def precio_por_descuento(cu, cv, descuento):
    """Del descuento comercial al precio por kWh que se le cobra al usuario."""
    return cu * (1 - descuento) - cv


# =========================================================
# 7. LOS PLANES
# =========================================================

#   Un plan es una COBERTURA: qué parte del consumo del usuario pone la CE.
#   El PDE se deriva de ahí, con la misma fórmula del techo individual del
#   Excel:  min(9,9 % , cobertura x consumo / generación).
#
#   El plan ESTÁNDAR (80 %) es exactamente ese techo. Los otros dos son el
#   mismo cálculo con otra cobertura.

#   ESTÁNDAR y PREMIUM se definen por COBERTURA: qué parte del consumo se
#   cubre. El BÁSICO se define por PDE: es la tajada más pequeña que tendría
#   un miembro si la comunidad se llenara (un 3 % para cada uno son ~33
#   miembros, porque los PDE suman 100 %).
#
#   El 3 % son 4.500 kWh FIJOS, así que a un cliente pequeño podrían salirle
#   más de lo que consume. Por eso se topa contra el Estándar: "el 3 %, sin
#   pasar del Estándar". Así los tres planes nunca se invierten entre sí.

def pde_por_cobertura(cobertura, consumo):
    """De 'quiero cubrir X % de mi consumo' al PDE que hay que declarar.

    Es la misma fórmula del techo individual del Excel. El tope del 9,9 %
    no es negociable: Art. 20 num. 1 iii) de la Res. CREG 101 072 de 2025.
    """
    return min(PDE_MAXIMO_LEGAL, cobertura * consumo / GENERACION_MENSUAL_KWH)



PDE_ESCENARIO_MINIMO = 0.03
PLAN_ESTANDAR = TOPE_CONSUMO
PLAN_PREMIUM = 1.00


def pde_escenario_minimo(consumo):
    """El piso: un PDE del 3 %, sin pasarse del plan Estándar."""
    return min(PDE_ESCENARIO_MINIMO, pde_por_cobertura(PLAN_ESTANDAR, consumo))


# =========================================================
# 8. DATOS DE LA COMUNIDAD PARA MOSTRAR
# =========================================================
#   No entran en ningún cálculo: son solo para escribirlos en pantalla.
#   Antes aquí vivía la lista de los 12 contratos con su PDE declarado. Se
#   quitó porque el PDE ya no sale de repartir la planta entre los miembros,
#   sino del plan que elige el usuario: la calculadora no necesita saber
#   quién más está adentro. repartir_por_consumo() sigue aquí abajo porque es
#   la función con la que se comprueba que este modelo da lo mismo que el
#   Excel del socio.

MIEMBROS_ACTUALES = 12


# =========================================================
# FORMATO Y ENTRADA
# =========================================================

def formatear(valor, decimales=0):
    if abs(valor) < 0.5 * (10 ** -decimales):
        valor = 0.0
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "@").replace(".", ",").replace("@", ".")


def cop(valor, decimales=0):
    return "$ " + formatear(valor, decimales)


def pct(valor, decimales=2):
    return formatear(valor * 100, decimales) + " %"


def texto_a_numero(texto):
    limpio = texto.strip().replace("$", "").replace(" ", "").replace("%", "")
    if "," in limpio:
        limpio = limpio.replace(".", "").replace(",", ".")
    elif limpio.count(".") > 1:
        limpio = limpio.replace(".", "")
    return float(limpio)


def preguntar(mensaje, minimo=None, maximo=None, ayuda=""):
    print(f"\n{mensaje}")
    if ayuda:
        print(f"   ({ayuda})")
    while True:
        try:
            valor = texto_a_numero(input("   > "))
        except (ValueError, EOFError):
            print("  Eso no parece un número. Intenta otra vez.")
            continue
        if minimo is not None and valor < minimo:
            print(f"  Tiene que ser mayor o igual a {formatear(minimo, 2)}.")
            continue
        if maximo is not None and valor > maximo:
            print(f"  Tiene que ser menor o igual a {formatear(maximo, 2)}.")
            continue
        return valor


def preguntar_si_no(mensaje, ayuda=""):
    print(f"\n{mensaje}")
    if ayuda:
        print(f"   ({ayuda})")
    while True:
        try:
            r = input("   > ").strip().lower()
        except EOFError:
            return True
        if r in ("s", "si", "sí", "y", "yes", "1"):
            return True
        if r in ("n", "no", "0"):
            return False
        print("  Responde 's' o 'n'.")


def titulo(texto):
    print("\n" + "=" * 78)
    print(f" {texto}")
    print("=" * 78)


def seccion(texto):
    print("\n" + "▔" * 78)
    print(f" {texto}")
    print("▔" * 78)


# =========================================================
# VALIDACIÓN REGULATORIA
# =========================================================

# =========================================================
# ASIGNACIÓN DE PDE
# =========================================================

def energia_asignada(pde):
    """kWh que le corresponden a un PDE en un mes."""
    return GENERACION_MENSUAL_KWH * pde


def repartir_por_consumo(consumos):
    """
    Se resuelve por rondas:
      1. Se reparte lo que queda proporcional al consumo de los que siguen libres.
      2. El que se pasa de su techo se fija ahi y sale de la reparticion.
      3. Lo que sobro se vuelve a repartir entre los que quedan.

    Devuelve (pdes, lambda, indices de los usuarios topados).
    """
    n = len(consumos)
    if n == 0:
        return [], 0.0, set()

    techos = [min(PDE_MAXIMO_LEGAL, TOPE_CONSUMO * c / GENERACION_MENSUAL_KWH)
              for c in consumos]

    # Si la suma de los techos no llega al 100 %, la cartera no puede absorber
    # toda la generacion: no hay reparto posible bajo estas reglas.
    if sum(techos) < 1.0 - 1e-12:
        raise ValueError(
            f"Los techos suman {pct(sum(techos), 2)}: la cartera no alcanza a absorber "
            f"el 100 % de la generacion. Hay que subir TOPE_CONSUMO (hoy "
            f"{pct(TOPE_CONSUMO, 0)}) o meter mas usuarios.")

    topados = set()
    lam = 0.0
    for _ in range(200):
        resto = 1.0 - sum(techos[i] for i in topados)
        base = sum(consumos[i] for i in range(n) if i not in topados)
        if base <= 0:
            break
        lam = resto / base
        nuevos = {i for i in range(n)
                  if i not in topados and lam * consumos[i] >= techos[i] - 1e-15}
        if not nuevos:
            break
        topados |= nuevos

    pdes = [techos[i] if i in topados else lam * consumos[i] for i in range(n)]

    # Ajuste final por decimales, para que sume 100 % exacto
    dif = 1.0 - sum(pdes)
    if abs(dif) > 1e-12:
        for i in sorted(range(n), key=lambda k: pdes[k], reverse=(dif < 0)):
            espacio = (techos[i] - pdes[i]) if dif > 0 else pdes[i]
            paso = dif if abs(dif) <= espacio else (espacio if dif > 0 else -espacio)
            pdes[i] += paso
            dif -= paso
            if abs(dif) <= 1e-12:
                break

    return pdes, lam, topados


# =========================================================
# MOTOR FINANCIERO  (Art. 26 Res. CREG 174/2021, lit. a)
# =========================================================

# La sección está organizada en tres bloques:
#
#   BLOQUE 1 -> ahorro_unitario_tipo1()  : cuánto se ahorra en UN kWh (el átomo)
#   BLOQUE 2 -> balance_mensual()        : las dos facturas del mes
#   BLOQUE 3 -> balance_mensual()        : la resta, que debe coincidir con B1 × kWh

# APARTE: umbrales_precio() NO calcula ningún ahorro. Es un semáforo para juzgar
# el precio acordado. Si se borrara, el ahorro saldría exactamente igual.
# =========================================================


#  semáforo del precio

def cv_facturado(cv, alumbrado=0.0):
    """Lo que el comercializador sigue cobrando por cada kWh que cubre la
    comunidad: el Cv, más su alumbrado público si ALUMBRADO_SOBRE_CV."""
    return cv * (1 + alumbrado) if ALUMBRADO_SOBRE_CV else cv


def umbrales_precio(cu, cv, contrib, alumbrado=0.0):
    """Solo dice si el precio es sano, alto o inviable."""
    return {

        "neutro_tarifa": cu - cv,

        "techo_absoluto": cu * (1 + contrib + alumbrado) - cv_facturado(cv, alumbrado),
    }


# BLOQUE 1: el ahorro de UN kWh (el átomo de todo el modelo)

def ahorro_unitario_tipo1(cu, cv, cu_ce, contrib, alumbrado=0.0):
    """
    lo que pasa cuando la ce entrega un kwh:

      1. Ese kWh desaparece de su factura de la red
      2. ...y con él desaparecen su contribución y su alumbrado público
      3. Pero el comercializador le cobra el Cv (con su alumbrado, si aplica)
      4. Y le paga a la comunidad su precio

    Neto:  CU × (1 + contrib + alumbrado) − Cv × (1 + alumbrado) − CU_CE

    Con alumbrado = 0 es exactamente la fórmula de antes.
    """
    cv_fact = cv_facturado(cv, alumbrado)

    # Pedazo 1: lo que gana en el precio de la energía.
    por_tarifa = cu - cv - cu_ce

    # Pedazo 2
    por_contribucion = cu * contrib if TIPO1_EXENTO_DE_CONTRIBUCION else 0.0

    # Pedazo 3: el alumbrado que deja de pagar sobre el CU, menos el que sigue
    # pagando sobre el Cv (si ALUMBRADO_SOBRE_CV).
    por_alumbrado = cu * alumbrado - (cv_fact - cv)

    total = por_tarifa + por_contribucion + por_alumbrado
    # lo que ese kWh le cuesta hoy, con contribución y alumbrado
    costo_red = cu * (1 + contrib + alumbrado)

    return {
        "por_tarifa": por_tarifa,
        "por_contribucion": por_contribucion,
        "por_alumbrado": por_alumbrado,
        "total": total,
        "costo_red": costo_red,
        "cv_facturado": cv_fact,
        "descuento_efectivo": total / costo_red if costo_red > 0 else 0.0,
    }


# BLOQUE 2 y 3: las dos facturas del mes, y la resta

def balance_mensual(consumo, pde, cu, cv, cu_ce, contrib, alumbrado=0.0):
    """Arma UN mes con el consumo promedio y saca el ahorro.

        (a = alumbrado público; 0 si no lo paga)

        SIN comunidad   consumo × cu × (1 + contrib + a)

        CON comunidad   (consumo−asignada) × cu × (1 + contrib + a)   = ....
                        asignada × Cv × (1 + a)                         = ....
                        asignada × cu_ce                                = ....
                                                                          ────────────
                                                                          $suma de los 3

        AHORRO = sin_ce − con_ce                 = $....

    Comprobación (BLOQUE 3): solo confirma, coge lo asignado y lo multiplica por el ahorro(CU × (1 + contribución + a) − Cv × (1 + a) − CU_CE = ...).
    """
    asignada = energia_asignada(pde)

    exc1 = min(asignada, consumo)
    exc2 = max(asignada - consumo, 0.0)

    # --- Factura SIN comunidad: compra todo su consumo a la red, con
    #     contribución y alumbrado público
    factura_sin = consumo * cu * (1 + contrib + alumbrado)

    # --- Factura CON comunidad: queda partida en tres renglones
    # 1) Lo que le sigue comprando a la red (lo que la CE no alcanzó a cubrir).
    #    Paga precio completo y sí carga contribución y alumbrado.
    energia_red = consumo - exc1
    pago_red = energia_red * cu * (1 + contrib + alumbrado)
    # 2) El cargo del Art. 26: por cada kWh permutado el comercializador acredita
    #    el CUv y cobra de vuelta el Cv. Este es el renglón que casi todos los
    #    modelos olvidan. Si ALUMBRADO_SOBRE_CV, el Cv carga su alumbrado.
    cargo_cv = exc1 * cv_facturado(cv, alumbrado)
    # 3) Lo que le paga a la comunidad. Modalidad "páguelo asignado": se le cobra
    #    TODO lo asignado, no solo lo permutado. Y no carga contribución ni
    #    alumbrado, porque no es el servicio público regulado sino una
    #    compraventa aparte, que no va en la factura del comercializador.
    pago_ce = asignada * cu_ce
    factura_con = pago_red + cargo_cv + pago_ce

    # --- BLOQUE 3: el ahorro es la resta. Debe coincidir con exc1 × ahorro
    #     unitario del BLOQUE 1 (lo verifica una prueba automática).
    ahorro = factura_sin - factura_con

    return {
        "asignada": asignada,
        "exc1": exc1,
        "exc2": exc2,
        "cobertura": asignada / consumo if consumo > 0 else 0.0,
        "energia_red": energia_red,
        "factura_sin": factura_sin,
        "pago_red": pago_red,
        "cargo_cv": cargo_cv,
        "pago_ce": pago_ce,
        "factura_con": factura_con,
        "ahorro_mes": ahorro,
        "ahorro_anual": ahorro * 12,
        "ahorro_pct": ahorro / factura_sin if factura_sin > 0 else 0.0,
    }


# --- Proyección: repite el mes del BLOQUE 2 una vez por año -----------------

def proyectar(consumo, pde, cu0, cv0, cu_ce0, contrib, anios, alumbrado=0.0):
    """Vuelve a armar el mismo mes año por año, moviendo solo los precios.

    El CU y el Cv suben con la inflación de la red; el CU_CE con la de la CE.
    El PDE no se mueve: se asume que el acuerdo con la comunidad se mantiene.
    El porcentaje de alumbrado público tampoco se mueve.

    Hoy las dos inflaciones están en 5 %. Con ellas iguales el ahorro crece en
    pesos —porque la factura también crece— pero se queda en el mismo
    porcentaje de la factura año tras año. El ahorro solo ganaría terreno en
    porcentaje si INFLACION_RED_ANUAL fuera mayor que INFLACION_CE_ANUAL.
    """
    filas = []
    acumulado = 0.0
    for a in range(anios):
        f = (1 + INFLACION_RED_ANUAL) ** a
        g = (1 + INFLACION_CE_ANUAL) ** a
        r = balance_mensual(consumo, pde, cu0 * f, cv0 * f, cu_ce0 * g, contrib,
                            alumbrado)
        acumulado += r["ahorro_anual"]
        filas.append({
            "anio": a + 1,
            "cu": cu0 * f,
            "cu_ce": cu_ce0 * g,
            "ahorro_anual": r["ahorro_anual"],
            "ahorro_pct": r["ahorro_pct"],
            "acumulado": acumulado,
        })
    return filas


# =========================================================
# PROGRAMA PRINCIPAL
# =========================================================

def main():
    titulo("CALCULADORA DE AHORRO · COMUNIDAD ENERGÉTICA")
    print(f" Planta: {formatear(GENERACION_MENSUAL_KWH, 0)} kWh/mes  ·  "
          f"{MIEMBROS_ACTUALES} miembros actuales")

    # ---------- 1. DATOS DEL USUARIO ----------
    seccion("1. DATOS DEL USUARIO")

    cu = preguntar("1. Costo unitario de la energía, CU (COP/kWh)",
                   minimo=1, maximo=5000,
                   ayuda="El valor por kWh de su factura actual, antes de contribución")

    cv = preguntar("2. Componente de comercialización, Cv (COP/kWh)",
                   minimo=0, maximo=cu,
                   ayuda="Está dentro del CU. El comercializador lo cobra por cada kWh permutado (Art. 26)")

    paga_contribucion = preguntar_si_no(
        "3. ¿El usuario paga contribución de solidaridad? (s/n)",
        ayuda="Sí: estratos 5 y 6, comerciales. No: industriales exentos por CIIU (Ley 1430/2010)")
    contrib = CONTRIBUCION if paga_contribucion else 0.0

    consumo = preguntar("4. Consumo PROMEDIO mensual (kWh)", minimo=1,
                        ayuda="Promedio de los últimos 6 a 12 meses")

    cu_ce = preguntar("5. Precio acordado con la comunidad, CU_CE (COP/kWh)", minimo=1,
                      ayuda="El precio al que la CE le venderá el kWh")

    anios = int(preguntar("6. Período de análisis (años)", minimo=1, maximo=25,
                          ayuda="Para la proyección con inflación"))

    # ---------- 2. DIAGNÓSTICO DEL PRECIO ----------
    seccion("2. DIAGNÓSTICO DEL PRECIO ACORDADO")

    umb = umbrales_precio(cu, cv, contrib)
    au = ahorro_unitario_tipo1(cu, cv, cu_ce, contrib)

    print(f"  Costo real del kWh en la red        = {cop(au['costo_red'], 2):>14}"
          f"   (CU x {formatear(1 + contrib, 2)})")
    print(f"  Precio acordado con la comunidad    = {cop(cu_ce, 2):>14}")

    if cu_ce >= umb["techo_absoluto"]:
        print("\n  >> Con este precio el usuario NO ahorra nada.")
        print(f"     El CU_CE tendría que bajar de {cop(umb['techo_absoluto'], 2)}.")
        return

    print("\n  DESGLOSE DEL AHORRO POR CADA kWh TIPO 1:")
    print(f"     Ahorro por tarifa (CU - Cv - CU_CE) = {cop(au['por_tarifa'], 2):>12}")
    print(f"     Ahorro por contribución (CU x {formatear(contrib, 2)}) = {cop(au['por_contribucion'], 2):>12}")
    print(f"     {'-' * 52}")
    print(f"     AHORRO UNITARIO TOTAL               = {cop(au['total'], 2):>12}")
    print(f"     Descuento efectivo sobre el costo real = {pct(au['descuento_efectivo'], 2):>9}")

    # ---------- 3. LOS TRES PLANES ----------
    seccion("3. LOS TRES PLANES")
    print("  El PDE sale de la cobertura del plan, topado en el 9,9 % legal.")
    print()
    print(f"  {'PLAN':<10}{'PDE':>9}{'kWh/MES':>11}{'COBERTURA':>11}"
          f"{'AHORRO/MES':>16}{'% FACTURA':>11}")
    print("-" * 78)

    resultados = {}
    for nombre, pde in (("Básico",   pde_escenario_minimo(consumo)),
                        ("Estándar", pde_por_cobertura(PLAN_ESTANDAR, consumo)),
                        ("Premium",  pde_por_cobertura(PLAN_PREMIUM, consumo))):
        r = balance_mensual(consumo, pde, cu, cv, cu_ce, contrib)
        resultados[nombre] = (pde, r)
        print(f"  {nombre:<10}{pct(pde, 3):>9}{formatear(r['asignada'], 0):>11}"
              f"{pct(r['cobertura'], 1):>11}{cop(r['ahorro_mes']):>16}"
              f"{pct(r['ahorro_pct'], 1):>11}")
    print("-" * 78)

    # Única validación que le corresponde a una calculadora: el tope individual
    # por usuario. Esta herramienta calcula para un cliente a la vez y no sabe
    # quién más está en la comunidad.
    peor = max(p for p, _ in resultados.values())
    if peor >= 0.10:
        print(f"  [ERROR] Un PDE de {pct(peor, 3)} rompe el Art. 20 num. 1 iii).")
        return
    print(f"  [OK] El PDE más alto es {pct(peor, 3)}, por debajo del 10 % (Art. 20 num. 1 iii).")

    tope_kwh = PDE_MAXIMO_LEGAL * GENERACION_MENSUAL_KWH
    if resultados["Premium"][1]["cobertura"] < 0.995:
        print(f"  [AVISO] El Premium no llega al 100 %: la ley no deja asignarle a un"
              f" solo usuario\n          más de {formatear(tope_kwh, 0)} kWh/mes"
              f" ({pct(resultados['Premium'][1]['cobertura'], 0)} de su consumo).")

    # ---------- 4. LA FACTURA CON EL PLAN ESTÁNDAR ----------
    pde_est, r = resultados["Estándar"]
    seccion("4. LA FACTURA CON EL PLAN ESTÁNDAR")

    et = lambda txt: f"     {txt:<44}"
    print("  ANTES:")
    print(et(f"{formatear(consumo, 0)} kWh x {cop(cu, 2)} x {formatear(1 + contrib, 2)}")
          + f"= {cop(r['factura_sin']):>14}")
    print("\n  AHORA:")
    print(et(f"Energía de la red ({formatear(r['energia_red'], 0)} kWh)")
          + f"= {cop(r['pago_red']):>14}")
    print(et(f"Cargo Cv sobre lo permutado ({formatear(r['exc1'], 0)} kWh)")
          + f"= {cop(r['cargo_cv']):>14}")
    print(et(f"Pago a la comunidad ({formatear(r['asignada'], 0)} kWh)")
          + f"= {cop(r['pago_ce']):>14}")
    print(f"     {'-' * 60}")
    print(et("TOTAL") + f"= {cop(r['factura_con']):>14}")
    print(f"\n  AHORRO: {cop(r['ahorro_mes'])} al mes  ·  {cop(r['ahorro_anual'])} al año"
          f"  ·  {pct(r['ahorro_pct'], 2)} de la factura")
    print(f"  Del ahorro, {cop(r['exc1'] * au['por_contribucion'], 0)} viene de la contribución"
          f" evitada y\n  {cop(r['exc1'] * au['por_tarifa'], 0)} del diferencial tarifario.")
    print("\n  Es un estimado: está calculado con el consumo promedio. Si un mes")
    print("  consume más, ahorra más; si consume menos, ahorra menos.")

    # ---------- 5. PROYECCIÓN ----------
    seccion(f"5. PROYECCIÓN A {anios} AÑO(S) — PLAN ESTÁNDAR")
    print(f"  Supuestos: red +{pct(INFLACION_RED_ANUAL, 1)}/año, "
          f"CE +{pct(INFLACION_CE_ANUAL, 1)}/año, PDE estático.")
    print()
    print(f"  {'AÑO':>4} {'CU RED':>12} {'CU CE':>12} {'AHORRO AÑO':>16} {'%':>8} {'ACUMULADO':>16}")
    print("-" * 78)
    for f in proyectar(consumo, pde_est, cu, cv, cu_ce, contrib, anios):
        print(f"  {f['anio']:>4} {cop(f['cu'], 2):>12} {cop(f['cu_ce'], 2):>12} "
              f"{cop(f['ahorro_anual']):>16} {pct(f['ahorro_pct'], 1):>8} {cop(f['acumulado']):>16}")
    print("-" * 78)

    print("\n  NOTA OPERATIVA: cambiar el PDE exige informar al comercializador con")
    print("  10 días hábiles de anticipación al inicio del ciclo de facturación (Art. 19).")


if __name__ == "__main__":
    main()
