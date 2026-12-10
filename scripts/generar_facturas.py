# /// script
# requires-python = ">=3.12"
# dependencies = ["reportlab>=4.2", "faker>=30", "pymupdf>=1.24", "pillow>=10"]
# ///
"""Genera 30 facturas PDF ficticias de proveedores para probar el sistema.

Uso (desde la raíz del repo):
    uv run scripts/generar_facturas.py

uv lee el bloque `/// script` de arriba e instala las dependencias en un entorno
aparte, así no se mezclan con las de la API.

Para cada factura se crean dos archivos en datos_prueba/facturas/:
- factura_NN.pdf: la factura, con una de 4 plantillas distintas; algunas "escaneadas"
  (imagen torcida y con ruido, sin texto seleccionable).
- factura_NN.json: la verdad de referencia.
    * "datos": exactamente lo que está impreso en el PDF. Es lo que debería devolver
      una extracción perfecta; el benchmark de la fase 2 compara la IA con esto.
    * "errores_esperados": las incidencias que debe detectar validacion.py (fase 2).

Todo es reproducible: misma semilla -> mismas facturas.
"""

import json
import random
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pymupdf
from faker import Faker
from PIL import Image, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Table, TableStyle

SEMILLA = 2026
SALIDA = Path(__file__).resolve().parent.parent / "datos_prueba" / "facturas"
CENTIMO = Decimal("0.01")

# Qué factura lleva qué particularidad (número de factura -> código esperado).
ERRORES = {
    5: "TOTAL_NO_CUADRA",
    9: "NIF_INVALIDO",
    13: "LINEAS_NO_CUADRAN",
    15: "CAMPO_FALTANTE",  # sin NIF del proveedor
    17: "IVA_NO_CUADRA",
    21: "FACTURA_DUPLICADA",  # mismo proveedor y número que la factura 3
    25: "FECHA_INCOHERENTE",  # vencimiento anterior a la emisión (aviso)
    28: "TIPO_IVA_DESCONOCIDO",  # una línea al 7 % (aviso)
}
DUPLICADA_DE = {21: 3}
ESCANEADAS = {4, 11, 18, 24, 29}
PLANTILLAS = ["clasica", "moderna", "minimal", "compacta"]

# ---------------------------------------------------------------------------
# NIF / CIF españoles con dígito de control válido
# ---------------------------------------------------------------------------
LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def nif_persona(rng: random.Random) -> str:
    """NIF de autónomo: 8 cifras + letra de control."""
    numero = rng.randint(10_000_000, 99_999_999)
    return f"{numero}{LETRAS_DNI[numero % 23]}"


def control_cif(digitos: str) -> int:
    """Dígito de control de un CIF a partir de sus 7 cifras."""
    pares = sum(int(d) for d in digitos[1::2])
    impares = 0
    for d in digitos[0::2]:
        doble = int(d) * 2
        impares += doble // 10 + doble % 10
    return (10 - (pares + impares) % 10) % 10


def cif_sociedad(rng: random.Random, letra: str = "B") -> str:
    """CIF de sociedad: B (S.L.) o A (S.A.) + 7 cifras + dígito de control."""
    digitos = f"{rng.randint(0, 9_999_999):07d}"
    return f"{letra}{digitos}{control_cif(digitos)}"


def estropear_nif(nif: str) -> str:
    """Cambia el carácter de control para que el NIF deje de ser válido."""
    ultimo = nif[-1]
    if ultimo.isdigit():
        return nif[:-1] + str((int(ultimo) + 3) % 10)
    return nif[:-1] + LETRAS_DNI[(LETRAS_DNI.index(ultimo) + 5) % 23]


# ---------------------------------------------------------------------------
# Datos ficticios
# ---------------------------------------------------------------------------
# Nombres inventados a propósito; las direcciones las pone Faker.
PROVEEDORES = [
    ("Papelería Riberas del Tormes S.L.", "B", "papeleria"),
    ("Suministros Informáticos Alcotán S.L.", "B", "informatica"),
    ("Limpiezas Brezo y Encina S.L.", "B", "limpieza"),
    ("Transportes Collado Verde S.A.", "A", "transporte"),
    ("Mantenimientos Peña Gorda S.L.", "B", "mantenimiento"),
    ("Cafés y Vending Los Almendros S.L.", "B", "vending"),
    ("Imprenta Gráficas del Cierzo S.A.", "A", "imprenta"),
    ("Lucía Ferrándiz Olmo", None, "consultoria"),  # autónoma: NIF de persona
    ("Asesoría Técnica Valdeoro S.L.", "B", "consultoria"),
    ("Ferretería Industrial Arlanza S.L.", "B", "mantenimiento"),
]

CONCEPTOS = {
    "papeleria": [
        ("Paquete folios A4 80 g (500 h)", "4.20", 21),
        ("Archivador de palanca lomo ancho", "2.95", 21),
        ("Caja bolígrafos azules (50 u)", "11.50", 21),
        ("Tóner compatible impresora láser", "38.90", 21),
        ("Agenda anual corporativa", "9.75", 21),
    ],
    "informatica": [
        ("Monitor 27 pulgadas IPS", "189.00", 21),
        ("Teclado y ratón inalámbricos", "34.50", 21),
        ("Disco SSD 1 TB", "72.40", 21),
        ("Licencia anual antivirus (puesto)", "24.00", 21),
        ("Hora de soporte técnico", "45.00", 21),
    ],
    "limpieza": [
        ("Servicio de limpieza de oficinas (mes)", "420.00", 21),
        ("Limpieza de cristales", "85.00", 21),
        ("Reposición de papel higiénico (caja)", "18.60", 21),
        ("Gel hidroalcohólico 5 L", "14.30", 21),
    ],
    "transporte": [
        ("Envío paquetería urgente 24 h", "8.90", 21),
        ("Porte completo Madrid - Zaragoza", "310.00", 21),
        ("Recogida en almacén", "25.00", 21),
        ("Seguro de mercancía", "12.00", 21),
    ],
    "mantenimiento": [
        ("Revisión anual de climatización", "160.00", 21),
        ("Sustitución de fluorescentes", "6.40", 21),
        ("Hora de técnico electricista", "38.00", 21),
        ("Juego de llaves combinadas", "27.80", 21),
        ("Caja de tornillería surtida", "15.20", 21),
    ],
    "vending": [
        ("Café en grano 1 kg", "16.90", 10),
        ("Leche UHT (pack 6 L)", "5.40", 10),
        ("Galletas surtidas (caja)", "7.25", 10),
        ("Alquiler máquina de café (mes)", "35.00", 21),
        ("Vasos de cartón (1000 u)", "19.80", 21),
    ],
    "imprenta": [
        ("Tarjetas de visita (500 u)", "29.00", 21),
        ("Folletos A5 a color (1000 u)", "145.00", 21),
        ("Libro de catálogo encuadernado", "12.00", 4),
        ("Lona publicitaria 2x1 m", "64.00", 21),
    ],
    "consultoria": [
        ("Horas de consultoría", "55.00", 21),
        ("Informe de auditoría interna", "650.00", 21),
        ("Formación in company (jornada)", "480.00", 21),
    ],
}


def euros(valor: Decimal) -> str:
    """Formato español: 1.234,56 €"""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto} €"


def numero_es(valor: Decimal) -> str:
    """Cantidades: 2 -> '2', 2.5 -> '2,5'"""
    return f"{valor.normalize():f}".replace(".", ",")


def fecha_es(valor: date) -> str:
    return valor.strftime("%d/%m/%Y")


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENTIMO, rounding=ROUND_HALF_UP)


@dataclass
class Linea:
    concepto: str
    cantidad: Decimal
    precio_unitario: Decimal
    tipo_iva: int

    @property
    def importe(self) -> Decimal:
        return redondear(self.cantidad * self.precio_unitario)


@dataclass
class Factura:
    n: int
    plantilla: str
    escaneada: bool
    proveedor_nombre: str
    proveedor_nif: str | None
    proveedor_direccion: str
    cliente_nombre: str
    cliente_nif: str
    cliente_direccion: str
    numero: str
    fecha_emision: date
    fecha_vencimiento: date
    lineas: list[Linea]
    # Importes impresos (pueden diferir de los correctos si la factura lleva un error)
    desglose: list[tuple[int, Decimal, Decimal]] = field(default_factory=list)
    base: Decimal = Decimal(0)
    cuota: Decimal = Decimal(0)
    total: Decimal = Decimal(0)
    errores: list[str] = field(default_factory=list)

    def calcular(self, error: str | None) -> None:
        """Calcula los importes y, si toca, introduce el error a propósito."""
        bases: dict[int, Decimal] = {}
        for linea in self.lineas:
            bases[linea.tipo_iva] = (
                bases.get(linea.tipo_iva, Decimal(0)) + linea.importe
            )

        if error == "LINEAS_NO_CUADRAN":
            # La base impresa no es la suma de las líneas (todo lo demás cuadra con ella)
            tipo = next(iter(bases))
            bases[tipo] += Decimal("25.00")

        self.desglose = [
            (tipo, base, redondear(base * tipo / 100))
            for tipo, base in sorted(bases.items())
        ]
        if error == "IVA_NO_CUADRA":
            tipo, base, cuota = self.desglose[0]
            self.desglose[0] = (tipo, base, cuota + Decimal("3.10"))

        self.base = sum((b for _, b, _ in self.desglose), Decimal(0))
        self.cuota = sum((c for _, _, c in self.desglose), Decimal(0))
        self.total = self.base + self.cuota
        if error == "TOTAL_NO_CUADRA":
            self.total += Decimal("10.00")

    def a_json(self) -> dict:
        return {
            "archivo": f"factura_{self.n:02d}.pdf",
            "plantilla": self.plantilla,
            "escaneada": self.escaneada,
            "errores_esperados": self.errores,
            "datos": {
                "proveedor": {
                    "nombre": self.proveedor_nombre,
                    "nif": self.proveedor_nif,
                    "direccion": self.proveedor_direccion,
                },
                "cliente": {"nombre": self.cliente_nombre, "nif": self.cliente_nif},
                "numero": self.numero,
                "fecha_emision": self.fecha_emision.isoformat(),
                "fecha_vencimiento": self.fecha_vencimiento.isoformat(),
                "lineas": [
                    {
                        "concepto": linea.concepto,
                        "cantidad": str(linea.cantidad),
                        "precio_unitario": str(linea.precio_unitario),
                        "tipo_iva": linea.tipo_iva,
                        "importe": str(linea.importe),
                    }
                    for linea in self.lineas
                ],
                "desglose_iva": [
                    {"tipo_iva": t, "base": str(b), "cuota": str(c)}
                    for t, b, c in self.desglose
                ],
                "base_imponible": str(self.base),
                "cuota_iva": str(self.cuota),
                "total": str(self.total),
            },
        }


def crear_facturas() -> list[Factura]:
    rng = random.Random(SEMILLA)
    fake = Faker("es_ES")
    Faker.seed(SEMILLA)

    def direccion() -> str:
        calle = fake.street_address().replace(" ,", ",")
        return f"{calle}, {fake.postcode()} {fake.city()}"

    cliente = (
        "Talleres Ejemplo del Norte S.L.",
        cif_sociedad(rng),
        direccion(),
    )
    proveedores = []
    for nombre, letra, sector in PROVEEDORES:
        nif = cif_sociedad(rng, letra) if letra else nif_persona(rng)
        prefijo = "".join(p[0] for p in nombre.split()[:2]).upper()
        proveedores.append((nombre, nif, direccion(), sector, prefijo))

    facturas: list[Factura] = []
    for n in range(1, 31):
        error = ERRORES.get(n)
        if n in DUPLICADA_DE:
            # Copia reenviada: mismos datos que la original, otra plantilla
            original = facturas[DUPLICADA_DE[n] - 1]
            siguiente = PLANTILLAS[(PLANTILLAS.index(original.plantilla) + 1) % 4]
            facturas.append(
                replace(
                    original, n=n, plantilla=siguiente, escaneada=False, errores=[error]
                )
            )
            continue

        nombre, nif, dir_prov, sector, prefijo = proveedores[(n * 7) % len(proveedores)]
        emision = date(2026, 1, 8) + timedelta(days=rng.randint(0, 300))
        vencimiento = emision + timedelta(days=rng.choice([0, 15, 30, 30, 60]))
        if error == "FECHA_INCOHERENTE":
            vencimiento = emision - timedelta(days=15)

        catalogo = CONCEPTOS[sector]
        elegidos = rng.sample(catalogo, k=rng.randint(1, min(4, len(catalogo))))
        lineas = []
        for concepto, precio, iva in elegidos:
            if concepto.startswith("Hora"):
                cantidad = Decimal(rng.choice(["1.5", "2", "3.5", "4", "6"]))
            elif Decimal(precio) >= 100:  # servicios caros: una o dos unidades
                cantidad = Decimal(rng.randint(1, 2))
            else:
                cantidad = Decimal(rng.randint(1, 12))
            lineas.append(Linea(concepto, cantidad, Decimal(precio), iva))
        if error == "TIPO_IVA_DESCONOCIDO":
            lineas[0].tipo_iva = 7

        if error == "NIF_INVALIDO":
            nif = estropear_nif(nif)
        if error == "CAMPO_FALTANTE":
            nif = None

        f = Factura(
            n=n,
            plantilla=PLANTILLAS[n % 4],
            escaneada=n in ESCANEADAS,
            proveedor_nombre=nombre,
            proveedor_nif=nif,
            proveedor_direccion=dir_prov,
            cliente_nombre=cliente[0],
            cliente_nif=cliente[1],
            cliente_direccion=cliente[2],
            numero=f"{prefijo}-{emision.year}-{rng.randint(1, 999):03d}",
            fecha_emision=emision,
            fecha_vencimiento=vencimiento,
            lineas=lineas,
            errores=[error] if error else [],
        )
        f.calcular(error)
        facturas.append(f)
    return facturas


# ---------------------------------------------------------------------------
# Plantillas (reportlab). Cada una dibuja la misma información de otra forma.
# ---------------------------------------------------------------------------
ANCHO, ALTO = A4


def tabla_lineas(
    f: Factura, cabecera: list[str], estilo: list, fuente: str = "Helvetica"
):
    filas = [cabecera] + [
        [
            linea.concepto,
            numero_es(linea.cantidad),
            euros(linea.precio_unitario),
            f"{linea.tipo_iva} %",
            euros(linea.importe),
        ]
        for linea in f.lineas
    ]
    tabla = Table(filas, colWidths=[78 * mm, 18 * mm, 28 * mm, 16 * mm, 30 * mm])
    tabla.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), fuente, 9),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                *estilo,
            ]
        )
    )
    return tabla


def nif_texto(f: Factura, etiqueta: str = "NIF") -> str | None:
    return f"{etiqueta}: {f.proveedor_nif}" if f.proveedor_nif else None


def dibujar_clasica(c: Canvas, f: Factura) -> None:
    c.setFont("Helvetica-Bold", 14)
    c.drawString(20 * mm, ALTO - 25 * mm, f.proveedor_nombre)
    c.setFont("Helvetica", 9)
    y = ALTO - 31 * mm
    for texto in [f.proveedor_direccion, nif_texto(f, "CIF/NIF")]:
        if texto:
            c.drawString(20 * mm, y, texto)
            y -= 5 * mm

    c.setFont("Helvetica-Bold", 20)
    c.drawRightString(ANCHO - 20 * mm, ALTO - 25 * mm, "FACTURA")
    c.setFont("Helvetica", 10)
    c.drawRightString(ANCHO - 20 * mm, ALTO - 32 * mm, f"Nº {f.numero}")
    c.drawRightString(
        ANCHO - 20 * mm, ALTO - 37 * mm, f"Fecha: {fecha_es(f.fecha_emision)}"
    )
    c.drawRightString(
        ANCHO - 20 * mm, ALTO - 42 * mm, f"Vencimiento: {fecha_es(f.fecha_vencimiento)}"
    )

    c.rect(20 * mm, ALTO - 75 * mm, 90 * mm, 22 * mm)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(23 * mm, ALTO - 58 * mm, "Facturar a:")
    c.setFont("Helvetica", 9)
    c.drawString(23 * mm, ALTO - 63 * mm, f.cliente_nombre)
    c.drawString(23 * mm, ALTO - 68 * mm, f"CIF: {f.cliente_nif}")
    c.drawString(23 * mm, ALTO - 73 * mm, f.cliente_direccion[:55])

    tabla = tabla_lineas(
        f,
        ["Concepto", "Cant.", "Precio", "IVA", "Importe"],
        [
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
        ],
    )
    _, h = tabla.wrapOn(c, ANCHO, ALTO)
    tabla.drawOn(c, 20 * mm, ALTO - 90 * mm - h)

    y = ALTO - 100 * mm - h
    filas = []
    for tipo, base, cuota in f.desglose:
        filas.append([f"Base imponible {tipo} %", euros(base)])
        filas.append([f"IVA {tipo} %", euros(cuota)])
    filas.append(["TOTAL FACTURA", euros(f.total)])
    totales = Table(filas, colWidths=[45 * mm, 30 * mm])
    totales.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), "Helvetica", 9),
                ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 11),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.black),
            ]
        )
    )
    _, h2 = totales.wrapOn(c, ANCHO, ALTO)
    totales.drawOn(c, ANCHO - 95 * mm, y - h2)

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(20 * mm, 20 * mm, "Forma de pago: transferencia bancaria a 30 días.")


def dibujar_moderna(c: Canvas, f: Factura) -> None:
    azul = colors.HexColor("#1f4e79")
    c.setFillColor(azul)
    c.rect(0, ALTO - 40 * mm, ANCHO, 40 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(20 * mm, ALTO - 20 * mm, f.proveedor_nombre.upper())
    c.setFont("Helvetica", 9)
    linea = f.proveedor_direccion
    if f.proveedor_nif:
        linea += f"  ·  NIF {f.proveedor_nif}"
    c.drawString(20 * mm, ALTO - 28 * mm, linea)
    c.setFillColor(colors.black)

    c.setFont("Helvetica-Bold", 10)
    c.drawString(20 * mm, ALTO - 55 * mm, "CLIENTE")
    c.drawString(120 * mm, ALTO - 55 * mm, "DATOS DE LA FACTURA")
    c.setFont("Helvetica", 9)
    for i, texto in enumerate(
        [f.cliente_nombre, f.cliente_nif, f.cliente_direccion[:50]]
    ):
        c.drawString(20 * mm, ALTO - (61 + 5 * i) * mm, texto)
    for i, texto in enumerate(
        [
            f"Número de factura: {f.numero}",
            f"Fecha de emisión: {fecha_es(f.fecha_emision)}",
            f"Fecha de vencimiento: {fecha_es(f.fecha_vencimiento)}",
        ]
    ):
        c.drawString(120 * mm, ALTO - (61 + 5 * i) * mm, texto)

    tabla = tabla_lineas(
        f,
        ["Descripción", "Uds.", "Precio unit.", "% IVA", "Subtotal"],
        [
            ("BACKGROUND", (0, 0), (-1, 0), azul),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [colors.white, colors.HexColor("#eef3f8")],
            ),
            ("LINEBELOW", (0, -1), (-1, -1), 1, azul),
        ],
    )
    _, h = tabla.wrapOn(c, ANCHO, ALTO)
    tabla.drawOn(c, 20 * mm, ALTO - 85 * mm - h)

    y = ALTO - 95 * mm - h
    c.setFont("Helvetica", 10)
    c.drawRightString(150 * mm, y, "Base imponible")
    c.drawRightString(ANCHO - 20 * mm, y, euros(f.base))
    for tipo, _, cuota in f.desglose:
        y -= 6 * mm
        c.drawRightString(150 * mm, y, f"IVA ({tipo} %)")
        c.drawRightString(ANCHO - 20 * mm, y, euros(cuota))
    y -= 10 * mm
    c.setFillColor(azul)
    c.rect(110 * mm, y - 3 * mm, ANCHO - 130 * mm, 10 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(113 * mm, y, "TOTAL")
    c.drawRightString(ANCHO - 23 * mm, y, euros(f.total))
    c.setFillColor(colors.black)


def dibujar_minimal(c: Canvas, f: Factura) -> None:
    c.setFont("Courier-Bold", 12)
    y = ALTO - 25 * mm
    c.drawString(20 * mm, y, f.proveedor_nombre)
    c.setFont("Courier", 9)
    for texto in [f.proveedor_direccion, nif_texto(f)]:
        if texto:
            y -= 5 * mm
            c.drawString(20 * mm, y, texto)

    y -= 15 * mm
    for etiqueta, valor in [
        ("Factura", f.numero),
        ("Fecha", fecha_es(f.fecha_emision)),
        ("Vence", fecha_es(f.fecha_vencimiento)),
        ("Cliente", f"{f.cliente_nombre} ({f.cliente_nif})"),
    ]:
        c.drawString(20 * mm, y, f"{etiqueta + ':':<10}{valor}")
        y -= 5 * mm

    tabla = tabla_lineas(
        f,
        ["concepto", "cant", "precio", "iva", "importe"],
        [("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black)],
        fuente="Courier",
    )
    _, h = tabla.wrapOn(c, ANCHO, ALTO)
    tabla.drawOn(c, 18 * mm, y - 5 * mm - h)

    y = y - 15 * mm - h
    c.line(20 * mm, y + 4 * mm, ANCHO - 20 * mm, y + 4 * mm)
    filas = [("base imponible", f.base)]
    filas += [(f"iva {t}%", cuota) for t, _, cuota in f.desglose]
    filas += [("TOTAL", f.total)]
    for etiqueta, valor in filas:
        if etiqueta == "TOTAL":
            c.setFont("Courier-Bold", 11)
        c.drawRightString(150 * mm, y, etiqueta)
        c.drawRightString(ANCHO - 20 * mm, y, euros(valor))
        y -= 5 * mm


def dibujar_compacta(c: Canvas, f: Factura) -> None:
    # Etiquetas abreviadas, como en muchas facturas reales
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(ANCHO / 2, ALTO - 18 * mm, f.proveedor_nombre)
    c.setFont("Helvetica", 8)
    centro = f.proveedor_direccion
    if f.proveedor_nif:
        centro += f" - C.I.F. {f.proveedor_nif}"
    c.drawCentredString(ANCHO / 2, ALTO - 23 * mm, centro)

    cabecera = Table(
        [
            ["Nº Fra.", "F. emisión", "F. vto.", "Cliente", "CIF cliente"],
            [
                f.numero,
                fecha_es(f.fecha_emision),
                fecha_es(f.fecha_vencimiento),
                f.cliente_nombre,
                f.cliente_nif,
            ],
        ],
        colWidths=[30 * mm, 22 * mm, 22 * mm, 68 * mm, 28 * mm],
    )
    cabecera.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), "Helvetica", 8),
                ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ]
        )
    )
    _, h0 = cabecera.wrapOn(c, ANCHO, ALTO)
    cabecera.drawOn(c, 20 * mm, ALTO - 32 * mm - h0)

    tabla = tabla_lineas(
        f,
        ["Artículo", "Cant", "P.U.", "IVA", "Total línea"],
        [
            ("FONT", (0, 0), (-1, -1), "Helvetica", 8),
            ("LINEABOVE", (0, 0), (-1, 0), 0.5, colors.grey),
            ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.grey),
        ],
    )
    _, h = tabla.wrapOn(c, ANCHO, ALTO)
    tabla.drawOn(c, 20 * mm, ALTO - 40 * mm - h0 - h)

    filas = [["% IVA", "B. Imp.", "Cuota"]]
    filas += [[f"{t} %", euros(b), euros(cu)] for t, b, cu in f.desglose]
    filas += [["", "Total B. Imp.", euros(f.base)], ["", "Total IVA", euros(f.cuota)]]
    filas += [["", "TOTAL A PAGAR", euros(f.total)]]
    resumen = Table(filas, colWidths=[18 * mm, 32 * mm, 28 * mm])
    resumen.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), "Helvetica", 8),
                ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7),
                ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 9),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LINEABOVE", (1, -1), (-1, -1), 0.5, colors.black),
            ]
        )
    )
    _, h2 = resumen.wrapOn(c, ANCHO, ALTO)
    resumen.drawOn(c, ANCHO - 98 * mm, ALTO - 50 * mm - h0 - h - h2)


DIBUJAR = {
    "clasica": dibujar_clasica,
    "moderna": dibujar_moderna,
    "minimal": dibujar_minimal,
    "compacta": dibujar_compacta,
}


def generar_pdf(f: Factura, ruta: Path) -> None:
    # invariant=1: sin fecha de creación ni ID aleatorio, para que el PDF sea reproducible
    c = Canvas(str(ruta), pagesize=A4, invariant=1)
    c.setTitle(f"Factura {f.numero}")
    DIBUJAR[f.plantilla](c, f)
    c.showPage()
    c.save()


def simular_escaneo(ruta: Path, rng: random.Random) -> None:
    """Convierte el PDF en una imagen torcida y con ruido, como un escaneo malo."""
    with pymupdf.open(ruta) as doc:
        pix = doc[0].get_pixmap(dpi=110, colorspace=pymupdf.csGRAY)
        imagen = Image.frombytes("L", (pix.width, pix.height), pix.samples)

    angulo = rng.uniform(1, 3) * rng.choice([-1, 1])
    imagen = imagen.rotate(angulo, expand=True, fillcolor=255, resample=Image.BICUBIC)
    ruido = Image.effect_noise(imagen.size, 18)
    imagen = Image.blend(imagen, ruido, 0.12).filter(ImageFilter.GaussianBlur(0.6))

    jpg = ruta.with_suffix(".jpg")
    imagen.save(jpg, quality=60)
    with pymupdf.open() as nuevo:
        pagina = nuevo.new_page(width=A4[0], height=A4[1])
        pagina.insert_image(pagina.rect, filename=str(jpg))
        nuevo.set_metadata({})  # sin fechas: reproducible
        nuevo.save(ruta, garbage=4, deflate=True, no_new_id=True)
    jpg.unlink()


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    rng_escaneo = random.Random(SEMILLA + 1)
    facturas = crear_facturas()
    for f in facturas:
        ruta_pdf = SALIDA / f"factura_{f.n:02d}.pdf"
        generar_pdf(f, ruta_pdf)
        if f.escaneada:
            simular_escaneo(ruta_pdf, rng_escaneo)
        ruta_pdf.with_suffix(".json").write_text(
            json.dumps(f.a_json(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    con_errores = sum(1 for f in facturas if f.errores)
    print(f"{len(facturas)} facturas generadas en {SALIDA}")
    print(
        f"  escaneadas: {sum(f.escaneada for f in facturas)}  ·  con incidencias: {con_errores}"
    )


if __name__ == "__main__":
    main()
