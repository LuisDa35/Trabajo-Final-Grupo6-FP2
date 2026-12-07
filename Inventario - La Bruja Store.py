"""
LA BRUJA STORE S.R.L. - CONTROL DE INVENTARIO
Fundamentos de Programación 2 - Trabajo Final - Grupo 6
"""

from abc import ABC, abstractmethod
from builtins import len, round
from datetime import date   # Luis Santa Cruz - Comando adicional agregado para las fechas

# =============================================================================
# SECCIÓN 1. CONSTANTES Y FUNCIONES DE VALIDACIÓN
# =============================================================================
IGV = 0.18                                   # RN-05: tasa combinada IGV + IPM

ESTADO_CRITICO = "CRÍTICO"                   # RN-02: estados del stock
ESTADO_BAJO = "BAJO"
ESTADO_OPTIMO = "ÓPTIMO"

MOV_ENTRADA = "ENTRADA"                      # RN-06: tipos del movimiento del Kardex
MOV_SALIDA = "SALIDA"
MOV_AJUSTE = "AJUSTE"

PEDIDO_EN_TRANSITO = "EN TRÁNSITO"           # RN-12: estados de un pedido
PEDIDO_RECIBIDO = "RECIBIDO"


def fecha_hoy():
    """Devuelve la fecha actual como texto dd/mm/aaaa."""
    return date.today().strftime("%d/%m/%Y")


def redondear(valor):
    """Redondea los importes a 2 decimales."""
    return round(valor, 2)


def numero_con_ceros(numero, ancho):
    """Devuelve el número como texto con ceros a la izquierda (7 -> 007)."""
    texto = str(numero)
    while len(texto) < ancho:
        texto = "0" + texto
    return texto


# =============================================================================
# SECCIÓN 2. EXCEPCIONES PERSONALIZADAS
# Todas heredan de InventarioError, que hereda de Exception. Se lanzan con raise
# desde las clases del modelo y se capturan con try...except en el menú.
# =============================================================================
class InventarioError(Exception):
    def __init__(self, titulo, mensaje):
        super().__init__(mensaje)
        self.__titulo = titulo
        self.__mensaje = mensaje

    def get_titulo(self):
        return self.__titulo

    def get_mensaje(self):
        return self.__mensaje

    def __str__(self):
        return self.__mensaje


class DatoInvalidoError(InventarioError):
    """Texto en un campo numérico, costo <= 0, opción fuera de rango, etc."""
    def __init__(self, mensaje):
        super().__init__("Dato inválido", mensaje)


class ProductoNoEncontradoError(InventarioError):
    def __init__(self, mensaje):
        super().__init__("Producto no encontrado", mensaje)


class PedidoNoEncontradoError(InventarioError):
    def __init__(self, mensaje):
        super().__init__("Pedido no encontrado", mensaje)


class StockInsuficienteError(InventarioError):
    def __init__(self, mensaje):
        super().__init__("Stock insuficiente", mensaje)


class OperacionNoPermitidaError(InventarioError):
    def __init__(self, mensaje):
        super().__init__("Operación no permitida", mensaje)


# --- funciones de validación (RN-10); usan try/except para detectar datos inválidos
def validar_texto(valor, nombre):
    try:
        texto = valor.strip()
    except AttributeError:
        raise DatoInvalidoError(f"{nombre} no puede estar vacío.")
    if texto == "":
        raise DatoInvalidoError(f"{nombre} no puede estar vacío.")
    return texto


def validar_numero_positivo(valor, nombre):
    try:
        numero = float(valor)
    except (ValueError, TypeError):
        raise DatoInvalidoError(f"{nombre} debe ser un número mayor que cero.")
    if numero <= 0:
        raise DatoInvalidoError(f"{nombre} debe ser un número mayor que cero.")
    return numero


def validar_entero(valor, nombre, minimo):
    try:
        numero = int(valor)
    except (ValueError, TypeError):
        raise DatoInvalidoError(f"{nombre} debe ser un número entero.")
    if numero != valor:
        raise DatoInvalidoError(f"{nombre} debe ser un número entero.")
    if numero < minimo:
        raise DatoInvalidoError(f"{nombre} debe ser mayor o igual a {minimo}.")
    return numero


# ===================================================================================
# SECCIÓN 3. CLASES DEL DOMINIO. Los atributos son privados (__atributo) y se acceden
# con métodos get_ y set_
# ===================================================================================
class ParametrosCategoria:
    """Parámetros del negocio de una categoría."""
    def __init__(self, margen, stock_minimo, stock_objetivo, cantidad_min_descuento, porcentaje_descuento):
        self.__margen = margen
        self.__stock_minimo = stock_minimo
        self.__stock_objetivo = stock_objetivo
        self.__cantidad_min_descuento = cantidad_min_descuento
        self.__porcentaje_descuento = porcentaje_descuento

    def get_margen(self):
        return self.__margen

    def get_stock_minimo(self):
        return self.__stock_minimo

    def get_stock_objetivo(self):
        return self.__stock_objetivo

    def get_cantidad_min_descuento(self):
        return self.__cantidad_min_descuento

    def get_porcentaje_descuento(self):
        return self.__porcentaje_descuento


class Movimiento:
    """Una línea del kardex. 'cantidad' lleva signo: + entradas, - salidas, +/- ajustes."""
    def __init__(self, fecha, tipo, referencia, cantidad, saldo):
        self.__fecha = fecha
        self.__tipo = tipo
        self.__referencia = referencia
        self.__cantidad = cantidad
        self.__saldo = saldo

    def get_fecha(self):
        return self.__fecha

    def get_tipo(self):
        return self.__tipo

    def get_referencia(self):
        return self.__referencia

    def get_cantidad(self):
        return self.__cantidad

    def get_saldo(self):
        return self.__saldo


class ObservadorStock(ABC):
    """Patrón Observer: quien quiera enterarse de los cambios de stock hereda de esta clase."""
    @abstractmethod
    def actualizar(self, producto):
        pass


class Producto(ABC):
    """Clase base abstracta de todos los productos de la tienda."""

    def __init__(self, codigo, marca, modelo, costo, stock=0):
        self.__codigo = validar_texto(codigo, "El código")
        self.__marca = validar_texto(marca, "La marca")
        self.__modelo = validar_texto(modelo, "El modelo")
        self.__costo = validar_numero_positivo(costo, "El costo")
        validar_entero(stock, "El stock", 0)
        self.__stock = 0
        self.__kardex = []
        self.__observadores = []
        if stock > 0:
            self.registrar_movimiento(MOV_ENTRADA, stock, "Stock inicial")

    # --- getters y setters (S1)
    def get_codigo(self):
        return self.__codigo

    def get_marca(self):
        return self.__marca

    def set_marca(self, marca):
        self.__marca = validar_texto(marca, "La marca")

    def get_modelo(self):
        return self.__modelo

    def set_modelo(self, modelo):
        self.__modelo = validar_texto(modelo, "El modelo")

    def get_costo(self):
        return self.__costo

    def set_costo(self, costo):
        self.__costo = validar_numero_positivo(costo, "El costo")

    def get_stock(self):
        """El stock solo cambia con registrar_movimiento (RN-06)."""
        return self.__stock

    def get_kardex(self):
        return self.__kardex

    # --- pasos que cada subclase debe implementar
    @abstractmethod
    def categoria(self):
        pass

    @abstractmethod
    def detalle_especifico(self):
        pass

    @abstractmethod
    def get_parametros(self):
        pass

    # --- patrón Template Method: la estructura de la ficha es común y el detalle lo pone cada subclase
    def ficha(self):
        p = self.get_parametros()
        return (f"Código         : {self.get_codigo()}\n"
                f"Categoría      : {self.categoria()}\n"
                f"Producto       : {self.get_marca()} {self.get_modelo()}\n"
                f"Costo unitario : S/ {self.get_costo():,.2f}\n"
                f"Margen         : {p.get_margen() * 100:.0f}%\n"
                f"Precio de venta: S/ {self.precio_venta():,.2f}\n"
                f"Stock          : {self.get_stock()} unidades (mínimo: {p.get_stock_minimo()})\n"
                f"Estado         : {self.estado_stock()}\n"
                f"Valor al costo : S/ {self.valor_al_costo():,.2f}\n"
                f"Detalle        : {self.detalle_especifico()}")

    # --- cálculos del negocio
    def precio_venta(self):
        """RN-01: precio = costo x (1 + margen de la categoría)."""
        return redondear(self.__costo * (1 + self.get_parametros().get_margen()))

    def estado_stock(self):
        """RN-02: estado según el stock mínimo de la categoría."""
        minimo = self.get_parametros().get_stock_minimo()
        if self.__stock <= minimo:
            return ESTADO_CRITICO
        elif self.__stock <= 2 * minimo:
            return ESTADO_BAJO
        else:
            return ESTADO_OPTIMO

    def valor_al_costo(self):
        """RN-09: valor al costo = costo x stock."""
        return redondear(self.__costo * self.__stock)

    # --- movimientos y kardex (RN-06)
    def registrar_movimiento(self, tipo, cantidad, referencia, fecha=""):
        if tipo == MOV_ENTRADA:
            validar_entero(cantidad, "La cantidad", 1)
            cambio = cantidad
        elif tipo == MOV_SALIDA:
            validar_entero(cantidad, "La cantidad", 1)
            if cantidad > self.__stock:
                raise StockInsuficienteError(f"solo hay {self.__stock} unidades disponibles.")
            cambio = -cantidad
        elif tipo == MOV_AJUSTE:
            validar_entero(cantidad, "El ajuste", -1000000)
            if cantidad == 0:
                raise DatoInvalidoError("el ajuste debe ser distinto de cero.")
            if self.__stock + cantidad < 0:
                raise DatoInvalidoError("el ajuste dejaría el stock en negativo.")
            cambio = cantidad
        else:
            raise DatoInvalidoError("tipo de movimiento no válido.")
        self.__stock = self.__stock + cambio
        if fecha == "":
            fecha = fecha_hoy()
        referencia = str(referencia).strip()
        if referencia == "":
            referencia = "-"
        movimiento = Movimiento(fecha, tipo, referencia, cambio, self.__stock)
        self.__kardex.append(movimiento)
        self.notificar()
        return movimiento

    # --- patrón Observer: Producto es el sujeto
    def agregar_observador(self, observador):
        if observador not in self.__observadores:
            self.__observadores.append(observador)

    def quitar_observador(self, observador):
        for i in range(len(self.__observadores)):
            if self.__observadores[i] is observador:
                self.__observadores.pop(i)
                return

    def notificar(self):
        for observador in self.__observadores:
            observador.actualizar(self)

    def __str__(self):
        return f"{self.get_codigo()} {self.get_marca()} {self.get_modelo()}"


class Procesador(Producto):
    def __init__(self, codigo, marca, modelo, costo, stock, nucleos, frecuencia_ghz, socket):
        self.__nucleos = validar_entero(nucleos, "Los núcleos", 1)
        self.__frecuencia_ghz = validar_numero_positivo(frecuencia_ghz, "La frecuencia")
        self.__socket = validar_texto(socket, "El socket")
        self.__parametros = ParametrosCategoria(0.12, 3, 9, 3, 0.02)
        super().__init__(codigo, marca, modelo, costo, stock)

    def categoria(self):
        return "Procesador"

    def get_parametros(self):
        return self.__parametros

    def detalle_especifico(self):
        return f"{self.__nucleos} núcleos | {self.__frecuencia_ghz:g} GHz | Socket {self.__socket}"


class PlacaMadre(Producto):
    def __init__(self, codigo, marca, modelo, costo, stock, socket, chipset, formato):
        self.__socket = validar_texto(socket, "El socket")
        self.__chipset = validar_texto(chipset, "El chipset")
        self.__formato = validar_texto(formato, "El formato")
        self.__parametros = ParametrosCategoria(0.15, 3, 9, 3, 0.03)
        super().__init__(codigo, marca, modelo, costo, stock)

    def categoria(self):
        return "Placa madre"

    def get_parametros(self):
        return self.__parametros

    def detalle_especifico(self):
        return f"Socket {self.__socket} | Chipset {self.__chipset} | Formato {self.__formato}"


class MemoriaRAM(Producto):
    def __init__(self, codigo, marca, modelo, costo, stock, capacidad_gb, tipo, velocidad_mhz):
        self.__capacidad_gb = validar_entero(capacidad_gb, "La capacidad", 1)
        self.__tipo = validar_texto(tipo, "El tipo de memoria")
        self.__velocidad_mhz = validar_entero(velocidad_mhz, "La velocidad", 1)
        self.__parametros = ParametrosCategoria(0.18, 8, 24, 4, 0.08)
        super().__init__(codigo, marca, modelo, costo, stock)

    def categoria(self):
        return "Memoria RAM"

    def get_parametros(self):
        return self.__parametros

    def detalle_especifico(self):
        return f"{self.__capacidad_gb} GB | {self.__tipo} | {self.__velocidad_mhz} MHz"


class Gabinete(Producto):
    def __init__(self, codigo, marca, modelo, costo, stock, formato, color):
        self.__formato = validar_texto(formato, "El formato compatible")
        self.__color = validar_texto(color, "El color")
        self.__parametros = ParametrosCategoria(0.22, 4, 12, 2, 0.05)
        super().__init__(codigo, marca, modelo, costo, stock)

    def categoria(self):
        return "Gabinete"

    def get_parametros(self):
        return self.__parametros

    def detalle_especifico(self):
        return f"Formato {self.__formato} | Color {self.__color}"


class Periferico(Producto):
    def __init__(self, codigo, marca, modelo, costo, stock, tipo, conectividad):
        self.__tipo = validar_texto(tipo, "El tipo de periférico")
        self.__conectividad = validar_texto(conectividad, "La conectividad")
        self.__parametros = ParametrosCategoria(0.30, 6, 18, 3, 0.05)
        super().__init__(codigo, marca, modelo, costo, stock)

    def categoria(self):
        return "Periférico"

    def get_parametros(self):
        return self.__parametros

    def detalle_especifico(self):
        return f"{self.__tipo} | {self.__conectividad}"


# ======================================================================================
# SECCIÓN 4. PATRONES DE DISEÑO
#   Factory Method : ProductoFactory     crea la subclase de Producto según la categoría
#   Strategy       : PoliticaDescuento   política de descuento intercambiable
#   Observer       : AlertaStockCritico  observador concreto de los cambios de stock
#   (Template Method está en Producto.ficha(), SECCIÓN 3)
# ======================================================================================
class ProductoFactory:
    """Crea el producto de la subclase que corresponde a la categoría (HU-01)."""

    def __init__(self):
        # categoría (en minúsculas) -> prefijo del código
        self.__prefijos = {"procesador": "PRO", "placa madre": "PLM", "memoria ram": "RAM",
                           "gabinete": "GAB", "periférico": "PER"}
        self.__nombres = ["Procesador", "Placa madre", "Memoria RAM", "Gabinete", "Periférico"]

    def get_categorias(self):
        return self.__nombres

    def get_prefijo(self, categoria):
        nombre = str(categoria).strip().lower()
        if nombre not in self.__prefijos:
            raise DatoInvalidoError(f"la categoría '{categoria}' no existe.")
        return self.__prefijos[nombre]

    def crear(self, categoria, datos):
        """datos es un diccionario con los datos comunes y los específicos de la categoría."""
        nombre = str(categoria).strip().lower()
        try:
            if nombre == "procesador":
                return Procesador(datos["codigo"], datos["marca"], datos["modelo"],
                                  datos["costo"], datos["stock"],
                                  datos["nucleos"], datos["frecuencia_ghz"], datos["socket"])
            elif nombre == "placa madre":
                return PlacaMadre(datos["codigo"], datos["marca"], datos["modelo"],
                                  datos["costo"], datos["stock"],
                                  datos["socket"], datos["chipset"], datos["formato"])
            elif nombre == "memoria ram":
                return MemoriaRAM(datos["codigo"], datos["marca"], datos["modelo"],
                                  datos["costo"], datos["stock"],
                                  datos["capacidad_gb"], datos["tipo"],
                                  datos["velocidad_mhz"])
            elif nombre == "gabinete":
                return Gabinete(datos["codigo"], datos["marca"], datos["modelo"],
                                datos["costo"], datos["stock"],
                                datos["formato"], datos["color"])
            elif nombre == "periférico":
                return Periferico(datos["codigo"], datos["marca"], datos["modelo"],
                                  datos["costo"], datos["stock"],
                                  datos["tipo"], datos["conectividad"])
        except KeyError:
            raise DatoInvalidoError("faltan datos para registrar el producto.")
        raise DatoInvalidoError(f"la categoría '{categoria}' no existe.")


class PoliticaDescuento(ABC):
    """Estrategia: calcula el descuento de una línea de venta."""
    @abstractmethod
    def calcular(self, producto, cantidad, subtotal_linea):
        pass


class DescuentoPorVolumen(PoliticaDescuento):
    """RN-04: descuento por producto cuando la cantidad alcanza el mínimo de su categoría."""
    def calcular(self, producto, cantidad, subtotal_linea):
        p = producto.get_parametros()
        if cantidad >= p.get_cantidad_min_descuento():
            return redondear(subtotal_linea * p.get_porcentaje_descuento())
        return 0.0


class SinDescuento(PoliticaDescuento):
    def calcular(self, producto, cantidad, subtotal_linea):
        return 0.0


class AlertaStockCritico(ObservadorStock):
    """RN-13: avisa cuando un movimiento deja el producto en estado CRÍTICO."""

    def __init__(self, mostrar=True):
        self.__mostrar = mostrar
        self.__alertas = []

    def get_alertas(self):
        return self.__alertas

    def actualizar(self, producto):
        if producto.estado_stock() == ESTADO_CRITICO:
            minimo = producto.get_parametros().get_stock_minimo()
            mensaje = (f"[ALERTA] {producto.get_codigo()} {producto.get_marca()} "
                       f"{producto.get_modelo()} quedó en estado CRÍTICO "
                       f"({producto.get_stock()} u., mínimo {minimo}).")
            self.__alertas.append(mensaje)
            if self.__mostrar:
                print(mensaje)


# =============================================================================
# SECCIÓN 5. OPERACIONES: VENTAS, PEDIDOS DE REPOSICIÓN, PLAN E INVENTARIO
# Relaciones: Inventario o-- Producto, Venta, PedidoReposicion (agregación);
# Venta *-- DetalleVenta, PedidoReposicion *-- LineaPedido, PlanReposicion *-- LineaReposicion
# (composición); DetalleVenta, LineaPedido y LineaReposicion --> Producto (asociación).
# =============================================================================
class DetalleVenta:
    def __init__(self, producto, cantidad, precio_unitario):
        self.__producto = producto
        self.__cantidad = cantidad
        self.__precio_unitario = precio_unitario

    def get_producto(self):
        return self.__producto

    def get_cantidad(self):
        return self.__cantidad

    def get_precio_unitario(self):
        return self.__precio_unitario

    def aumentar(self, cantidad):
        self.__cantidad = self.__cantidad + cantidad

    def subtotal(self):
        return redondear(self.__precio_unitario * self.__cantidad)

    def descuento(self, politica):
        return politica.calcular(self.__producto, self.__cantidad, self.subtotal())


class Venta:
    def __init__(self, codigo, fecha, politica):
        self.__codigo = codigo
        self.__fecha = fecha
        self.__politica = politica
        self.__detalles = []

    def get_codigo(self):
        return self.__codigo

    def get_fecha(self):
        return self.__fecha

    def get_detalles(self):
        return self.__detalles

    def agregar_detalle(self, producto, cantidad):
        """RN-03: no se puede vender más que el stock disponible (contando lo ya agregado)."""
        validar_entero(cantidad, "La cantidad", 1)
        existente = None
        for detalle in self.__detalles:
            if detalle.get_producto() is producto:
                existente = detalle
        ya_agregado = 0
        if existente is not None:
            ya_agregado = existente.get_cantidad()
        if ya_agregado + cantidad > producto.get_stock():
            raise StockInsuficienteError(f"solo hay {producto.get_stock()} unidades disponibles.")
        if existente is not None:
            existente.aumentar(cantidad)
        else:
            self.__detalles.append(DetalleVenta(producto, cantidad, producto.precio_venta()))

    def subtotal(self):
        total = 0
        for detalle in self.__detalles:
            total = total + detalle.subtotal()
        return redondear(total)

    def descuento(self):
        total = 0
        for detalle in self.__detalles:
            total = total + detalle.descuento(self.__politica)
        return redondear(total)

    def base_imponible(self):
        return redondear(self.subtotal() - self.descuento())

    def igv(self):
        return redondear(self.base_imponible() * IGV)

    def total(self):
        return redondear(self.base_imponible() + self.igv())


class LineaPedido:
    def __init__(self, producto, cantidad):
        self.__producto = producto
        self.__cantidad = cantidad

    def get_producto(self):
        return self.__producto

    def get_cantidad(self):
        return self.__cantidad

    def costo(self):
        return redondear(self.__producto.get_costo() * self.__cantidad)


class PedidoReposicion:
    def __init__(self, codigo, fecha, lineas):
        self.__codigo = codigo
        self.__fecha = fecha
        self.__estado = PEDIDO_EN_TRANSITO
        self.__lineas = lineas

    def get_codigo(self):
        return self.__codigo

    def get_fecha(self):
        return self.__fecha

    def get_estado(self):
        return self.__estado

    def get_lineas(self):
        return self.__lineas

    def unidades_de(self, producto):
        total = 0
        for linea in self.__lineas:
            if linea.get_producto() is producto:
                total = total + linea.get_cantidad()
        return total

    def costo_total(self):
        total = 0
        for linea in self.__lineas:
            total = total + linea.costo()
        return redondear(total)

    def marcar_recibido(self):
        if self.__estado == PEDIDO_RECIBIDO:
            raise OperacionNoPermitidaError(f"el pedido {self.__codigo} ya fue recibido.")
        self.__estado = PEDIDO_RECIBIDO


class LineaReposicion:
    def __init__(self, producto, stock_actual, en_transito, stock_objetivo, cantidad_reponer):
        self.__producto = producto
        self.__stock_actual = stock_actual
        self.__en_transito = en_transito
        self.__stock_objetivo = stock_objetivo
        self.__cantidad_reponer = cantidad_reponer

    def get_producto(self):
        return self.__producto

    def get_stock_actual(self):
        return self.__stock_actual

    def get_en_transito(self):
        return self.__en_transito

    def get_stock_objetivo(self):
        return self.__stock_objetivo

    def get_cantidad_reponer(self):
        return self.__cantidad_reponer

    def costo(self):
        return redondear(self.__producto.get_costo() * self.__cantidad_reponer)


class PlanReposicion:
    def __init__(self, lineas):
        self.__lineas = lineas

    def get_lineas(self):
        return self.__lineas

    def costo_total(self):
        total = 0
        for linea in self.__lineas:
            total = total + linea.costo()
        return redondear(total)

    def cabe_en_presupuesto(self, presupuesto):
        return self.costo_total() <= presupuesto

    def faltante(self, presupuesto):
        if self.costo_total() > presupuesto:
            return redondear(self.costo_total() - presupuesto)
        return 0.0

    def sobrante(self, presupuesto):
        if presupuesto > self.costo_total():
            return redondear(presupuesto - self.costo_total())
        return 0.0


class Inventario:
    """Administra los productos (diccionario por código), las ventas y los pedidos."""

    def __init__(self, observador=None):
        self.__productos = {}
        self.__ventas = []
        self.__pedidos = []
        self.__fabrica = ProductoFactory()
        self.__politica_descuento = DescuentoPorVolumen()
        if observador is None:
            observador = AlertaStockCritico()
        self.__observador = observador

    def get_fabrica(self):
        return self.__fabrica

    def get_observador(self):
        return self.__observador

    # --- productos (HU-01, HU-02, HU-03)
    def registrar_producto(self, categoria, datos):
        prefijo = self.__fabrica.get_prefijo(categoria)
        numero = 1
        for codigo in self.__productos:
            if codigo[0:len(prefijo) + 1] == prefijo + "-":
                numero = numero + 1
        datos["codigo"] = prefijo + "-" + numero_con_ceros(numero, 3)
        producto = self.__fabrica.crear(categoria, datos)
        producto.agregar_observador(self.__observador)
        self.__productos[producto.get_codigo()] = producto
        return producto

    def obtener(self, codigo):
        codigo = str(codigo).strip().upper()
        if codigo not in self.__productos:
            raise ProductoNoEncontradoError(f"no existe el código {codigo}.")
        return self.__productos[codigo]

    def listar(self):
        codigos = list(self.__productos.keys())
        codigos.sort()
        productos = []
        for codigo in codigos:
            productos.append(self.__productos[codigo])
        return productos

    def buscar_por_texto(self, texto):
        texto = validar_texto(texto, "El texto de búsqueda").lower()
        encontrados = []
        for p in self.listar():
            if texto in p.get_marca().lower() or texto in p.get_modelo().lower():
                encontrados.append(p)
        return encontrados

    def buscar_por_categoria(self, categoria):
        self.__fabrica.get_prefijo(categoria)          # valida que la categoría exista
        nombre = str(categoria).strip().lower()
        encontrados = []
        for p in self.listar():
            if p.categoria().lower() == nombre:
                encontrados.append(p)
        return encontrados

    # --- movimientos (HU-07, HU-10, HU-11)
    def registrar_ingreso(self, codigo, cantidad, referencia):
        producto = self.obtener(codigo)
        producto.registrar_movimiento(MOV_ENTRADA, cantidad, referencia)
        return producto

    def registrar_conteo(self, codigo, contado):
        """RN-07: ajusta el stock al conteo físico. Devuelve la diferencia (contado - sistema)."""
        producto = self.obtener(codigo)
        validar_entero(contado, "El stock contado", 0)
        diferencia = contado - producto.get_stock()
        if diferencia != 0:
            producto.registrar_movimiento(MOV_AJUSTE, diferencia, "Conteo físico")
        return diferencia

    # --- ventas (HU-08, HU-09)
    def nueva_venta(self):
        codigo = "V-" + numero_con_ceros(len(self.__ventas) + 1, 4)
        return Venta(codigo, fecha_hoy(), self.__politica_descuento)

    def confirmar_venta(self, venta):
        if len(venta.get_detalles()) == 0:
            raise DatoInvalidoError("la venta debe tener al menos un producto.")
        for detalle in venta.get_detalles():          # primero se valida todo
            if detalle.get_cantidad() > detalle.get_producto().get_stock():
                raise StockInsuficienteError(f"solo hay {detalle.get_producto().get_stock()} unidades disponibles.")
        for detalle in venta.get_detalles():          # luego se descuenta el stock
            detalle.get_producto().registrar_movimiento(MOV_SALIDA, detalle.get_cantidad(),
                                                        venta.get_codigo(), venta.get_fecha())
        self.__ventas.append(venta)
        return venta

    def registrar_venta(self, lineas):
        """lineas es una lista de tuplas (codigo, cantidad)."""
        venta = self.nueva_venta()
        for linea in lineas:
            venta.agregar_detalle(self.obtener(linea[0]), linea[1])
        return self.confirmar_venta(venta)

    # --- alertas y reposición (HU-12, HU-13, HU-19)
    def productos_criticos(self):
        criticos = []
        for p in self.listar():
            if p.estado_stock() == ESTADO_CRITICO:
                criticos.append(p)
        return criticos

    def unidades_en_transito(self, producto):
        total = 0
        for pedido in self.__pedidos:
            if pedido.get_estado() == PEDIDO_EN_TRANSITO:
                total = total + pedido.unidades_de(producto)
        return total

    def pedidos_en_transito(self):
        pendientes = []
        for pedido in self.__pedidos:
            if pedido.get_estado() == PEDIDO_EN_TRANSITO:
                pendientes.append(pedido)
        return pendientes

    def registrar_pedido(self, lineas):
        """lineas es una lista de tuplas (codigo, cantidad). El pedido queda EN TRÁNSITO y no cambia el stock."""
        if len(lineas) == 0:
            raise DatoInvalidoError("el pedido debe tener al menos un producto.")
        lineas_pedido = []
        for linea in lineas:
            cantidad = validar_entero(linea[1], "La cantidad", 1)
            lineas_pedido.append(LineaPedido(self.obtener(linea[0]), cantidad))
        codigo = "PED-" + numero_con_ceros(len(self.__pedidos) + 1, 3)
        pedido = PedidoReposicion(codigo, fecha_hoy(), lineas_pedido)
        self.__pedidos.append(pedido)
        return pedido

    def recibir_pedido(self, codigo):
        codigo = str(codigo).strip().upper()
        pedido = None
        for p in self.__pedidos:
            if p.get_codigo() == codigo:
                pedido = p
        if pedido is None:
            raise PedidoNoEncontradoError(f"no existe el pedido {codigo}.")
        if pedido.get_estado() == PEDIDO_RECIBIDO:
            raise OperacionNoPermitidaError(f"el pedido {codigo} ya fue recibido.")
        for linea in pedido.get_lineas():
            linea.get_producto().registrar_movimiento(MOV_ENTRADA, linea.get_cantidad(), codigo)
        pedido.marcar_recibido()
        return pedido

    def generar_plan(self, presupuesto):
        """RN-08: cantidad a reponer = objetivo - (stock + tránsito), nunca menor que 0."""
        validar_numero_positivo(presupuesto, "El presupuesto")
        lineas = []
        for p in self.productos_criticos():
            transito = self.unidades_en_transito(p)
            objetivo = p.get_parametros().get_stock_objetivo()
            cantidad = objetivo - (p.get_stock() + transito)
            if cantidad > 0:
                lineas.append(LineaReposicion(p, p.get_stock(), transito, objetivo, cantidad))
        return PlanReposicion(lineas)

    def get_ventas(self):
        return self.__ventas

    def get_pedidos(self):
        return self.__pedidos


# =============================================================================
# SECCIÓN 6. MENÚ DE CONSOLA (HU-17 y HU-18)
# El menú captura las excepciones InventarioError con try...except, muestra el
# mensaje y vuelve a pedir el dato sin cerrar el programa.
# =============================================================================
class MenuConsola:
    def __init__(self, inventario):
        self.__inventario = inventario
        self.__ancho = 68
        # datos específicos que se piden según la categoría: (campo, pregunta, tipo)
        self.__campos = {
            "Procesador": [("nucleos", "Núcleos", "entero"), ("frecuencia_ghz", "Frecuencia (GHz)", "decimal"),
                           ("socket", "Socket", "texto")],
            "Placa madre": [("socket", "Socket", "texto"), ("chipset", "Chipset", "texto"),
                            ("formato", "Formato (ATX/mATX)", "texto")],
            "Memoria RAM": [("capacidad_gb", "Capacidad (GB)", "entero"), ("tipo", "Tipo de memoria (DDR4/DDR5)", "texto"),
                            ("velocidad_mhz", "Velocidad (MHz)", "entero")],
            "Gabinete": [("formato", "Formato compatible", "texto"), ("color", "Color", "texto")],
            "Periférico": [("tipo", "Tipo (teclado, mouse, etc.)", "texto"),
                           ("conectividad", "Conectividad (USB/inalámbrico)", "texto")],
        }

    # ------------------------------------------------------------ utilidades de pantalla
    def __linea(self, caracter="="):
        print(caracter * self.__ancho)

    def __titulo(self, texto, extra=""):
        self.__linea()
        print("  " + texto)
        if extra != "":
            print("  " + extra)
        self.__linea()

    def __mostrar_error(self, error):
        print(f"[ERROR] {error.get_titulo()}: {error.get_mensaje()}")

    def __opcion_invalida(self):
        print("[ERROR] Opción no válida. Intente nuevamente.")

    def __leer_entero(self, mensaje, nombre, minimo):
        """Pide un entero hasta que sea válido (HU-17)."""
        while True:
            texto = input(mensaje).strip()
            try:
                numero = int(texto)
                return validar_entero(numero, nombre, minimo)
            except ValueError:
                print(f"[ERROR] Dato inválido: {nombre} debe ser un número entero.")
            except InventarioError as e:
                self.__mostrar_error(e)

    def __leer_decimal(self, mensaje, nombre):
        while True:
            texto = input(mensaje).strip().replace(",", "")
            try:
                return validar_numero_positivo(texto, nombre)
            except InventarioError as e:
                self.__mostrar_error(e)

    def __leer_texto(self, mensaje, nombre):
        while True:
            try:
                return validar_texto(input(mensaje), nombre)
            except InventarioError as e:
                self.__mostrar_error(e)

    # ------------------------------------------------------------ menú principal
    def ejecutar(self):
        while True:
            self.__linea()
            print("   LA BRUJA STORE S.R.L. - CONTROL DE INVENTARIO")
            self.__linea()
            print("MENÚ PRINCIPAL")
            print("")
            print("1. Gestión de productos")
            print("2. Movimientos de inventario")
            print("3. Reportes y alertas")
            print("0. Salir")
            self.__linea("-")
            opcion = input("Seleccione una opción: ").strip()
            if opcion == "1":
                self.__menu_productos()
            elif opcion == "2":
                self.__menu_movimientos()
            elif opcion == "3":
                self.__menu_reportes()
            elif opcion == "0":
                print("Hasta pronto.")
                return
            else:
                self.__opcion_invalida()

    def __menu_productos(self):
        while True:
            self.__titulo("GESTIÓN DE PRODUCTOS")
            print("  1. Registrar producto")
            print("  2. Listar inventario")
            print("  3. Consultar producto")
            print("  0. Volver al menú principal")
            self.__linea("-")
            opcion = input("Seleccione una opción: ").strip()
            try:
                if opcion == "1":
                    self.__registrar_producto()
                elif opcion == "2":
                    self.__listar_inventario()
                elif opcion == "3":
                    self.__consultar_producto()
                elif opcion == "0":
                    return
                else:
                    self.__opcion_invalida()
            except InventarioError as e:
                self.__mostrar_error(e)

    def __menu_movimientos(self):
        while True:
            self.__titulo("MOVIMIENTOS DE INVENTARIO")
            print("  1. Registrar ingreso de mercadería")
            print("  2. Registrar venta")
            print("  3. Consultar kardex de un producto")
            print("  4. Conteo físico y ajuste de stock")
            print("  5. Registrar pedido de reposición")
            print("  6. Recibir pedido en tránsito")
            print("  0. Volver al menú principal")
            self.__linea("-")
            opcion = input("Seleccione una opción: ").strip()
            try:
                if opcion == "1":
                    self.__ingreso()
                elif opcion == "2":
                    self.__venta()
                elif opcion == "3":
                    self.__kardex()
                elif opcion == "4":
                    self.__conteo()
                elif opcion == "5":
                    self.__pedido()
                elif opcion == "6":
                    self.__recibir()
                elif opcion == "0":
                    return
                else:
                    self.__opcion_invalida()
            except InventarioError as e:
                self.__mostrar_error(e)

    def __menu_reportes(self):
        while True:
            self.__titulo("REPORTES Y ALERTAS")
            print("  1. Alertas de stock crítico")
            print("  2. Plan de reposición")
            print("  0. Volver al menú principal")
            self.__linea("-")
            opcion = input("Seleccione una opción: ").strip()
            try:
                if opcion == "1":
                    self.__alertas()
                elif opcion == "2":
                    self.__plan()
                elif opcion == "0":
                    return
                else:
                    self.__opcion_invalida()
            except InventarioError as e:
                self.__mostrar_error(e)

    # ------------------------------------------------------------ HU-01
    def __registrar_producto(self):
        self.__titulo("REGISTRAR PRODUCTO")
        print("  Categorías disponibles:")
        categorias = self.__inventario.get_fabrica().get_categorias()
        for i in range(len(categorias)):
            print(f"    {i + 1}. {categorias[i]}")
        self.__linea("-")
        numero = self.__leer_entero("Seleccione la categoría: ", "la categoría", 1)
        if numero > len(categorias):
            raise DatoInvalidoError("la categoría elegida no está en la lista.")
        categoria = categorias[numero - 1]
        datos = {}
        datos["marca"] = self.__leer_texto("Marca: ", "la marca")
        datos["modelo"] = self.__leer_texto("Modelo: ", "el modelo")
        datos["costo"] = self.__leer_decimal("Costo unitario (S/): ", "el costo")
        datos["stock"] = self.__leer_entero("Stock inicial: ", "el stock", 0)
        for campo in self.__campos[categoria]:
            if campo[2] == "entero":
                datos[campo[0]] = self.__leer_entero(campo[1] + ": ", campo[1].lower(), 1)
            elif campo[2] == "decimal":
                datos[campo[0]] = self.__leer_decimal(campo[1] + ": ", campo[1].lower())
            else:
                datos[campo[0]] = self.__leer_texto(campo[1] + ": ", campo[1].lower())
        p = self.__inventario.registrar_producto(categoria, datos)
        margen = p.get_parametros().get_margen() * 100
        self.__linea("-")
        print(f"[OK] Producto registrado con el código {p.get_codigo()}.")
        print(f"     Precio de venta calculado (margen {margen:.0f}%): S/ {p.precio_venta():,.2f}")
        print(f"     Stock mínimo de la categoría: {p.get_parametros().get_stock_minimo()} unidades "
              f"(estado: {p.estado_stock()})")

    # ------------------------------------------------------------ HU-02
    def __listar_inventario(self):
        productos = self.__inventario.listar()
        self.__titulo("LISTADO DE INVENTARIO (importes en S/)")
        if len(productos) == 0:
            print("El inventario está vacío.")
            return
        print(f"{'CÓDIGO':<8} {'PRODUCTO':<26}{'COSTO':>9}{'P.VENTA':>10}{'STOCK':>6}  ESTADO")
        self.__linea("-")
        criticos = 0
        bajos = 0
        optimos = 0
        for p in productos:
            estado = p.estado_stock()
            if estado == ESTADO_CRITICO:
                criticos = criticos + 1
            elif estado == ESTADO_BAJO:
                bajos = bajos + 1
            else:
                optimos = optimos + 1
            nombre = (p.get_marca() + " " + p.get_modelo())[:25]
            print(f"{p.get_codigo():<8} {nombre:<26}{p.get_costo():>9,.2f}{p.precio_venta():>10,.2f}"
                  f"{p.get_stock():>6}  {estado}")
        self.__linea("-")
        print(f"Productos: {len(productos)}   Crítico: {criticos}   Bajo: {bajos}   Óptimo: {optimos}")

    # ------------------------------------------------------------ HU-03
    def __consultar_producto(self):
        self.__titulo("CONSULTAR PRODUCTO")
        print("  Buscar por:")
        print("    1. Código")
        print("    2. Marca o modelo")
        print("    3. Categoría")
        self.__linea("-")
        criterio = input("Seleccione el criterio: ").strip()
        if criterio == "1":
            codigo = input("Ingrese el código: ")
            self.__linea("-")
            print(self.__inventario.obtener(codigo).ficha())
        elif criterio == "2":
            texto = input("Ingrese marca o modelo: ")
            self.__mostrar_coincidencias(self.__inventario.buscar_por_texto(texto))
        elif criterio == "3":
            categorias = self.__inventario.get_fabrica().get_categorias()
            for i in range(len(categorias)):
                print(f"    {i + 1}. {categorias[i]}")
            numero = self.__leer_entero("Seleccione la categoría: ", "la categoría", 1)
            if numero > len(categorias):
                raise DatoInvalidoError("la categoría elegida no está en la lista.")
            self.__mostrar_coincidencias(self.__inventario.buscar_por_categoria(categorias[numero - 1]))
        else:
            self.__opcion_invalida()

    def __mostrar_coincidencias(self, productos):
        self.__linea("-")
        if len(productos) == 0:
            print("No se encontraron productos con ese criterio.")
        elif len(productos) == 1:
            print(productos[0].ficha())
        else:
            for p in productos:
                nombre = p.get_marca() + " " + p.get_modelo()
                print(f"{p.get_codigo():<8} {nombre:<26} stock {p.get_stock():>3}  {p.estado_stock()}")

    # ------------------------------------------------------------ HU-07
    def __ingreso(self):
        print("")
        print("REGISTRAR INGRESO DE MERCADERÍA")
        p = self.__inventario.obtener(input("Código del producto: "))
        print(f"  {p.get_marca()} {p.get_modelo()} ({p.categoria()}) | Stock actual: {p.get_stock()}")
        cantidad = self.__leer_entero("Cantidad que ingresa: ", "la cantidad", 1)
        referencia = input("Referencia (guía o factura): ")
        self.__inventario.registrar_ingreso(p.get_codigo(), cantidad, referencia)
        self.__linea("-")
        print(f"[OK] Ingreso registrado. Nuevo stock de {p.get_codigo()}: {p.get_stock()} unidades.")
        print(f"     Estado del producto: {p.estado_stock()}")

    # ------------------------------------------------------------ HU-08 y HU-09
    def __venta(self):
        print("")
        print("REGISTRAR VENTA")
        venta = self.__inventario.nueva_venta()
        while True:
            codigo = input("Código del producto (0 para finalizar): ").strip()
            if codigo == "0":
                break
            try:
                p = self.__inventario.obtener(codigo)
            except InventarioError as e:
                self.__mostrar_error(e)
                continue
            print(f"  {p.get_marca()} {p.get_modelo()} | P. venta: S/ {p.precio_venta():,.2f} | Stock: {p.get_stock()}")
            while True:
                cantidad = self.__leer_entero("Cantidad (0 para omitir): ", "la cantidad", 0)
                if cantidad == 0:
                    break
                try:
                    venta.agregar_detalle(p, cantidad)
                    print("[OK] Producto agregado a la venta.")
                    break
                except InventarioError as e:
                    self.__mostrar_error(e)
            print("")
        if len(venta.get_detalles()) == 0:
            print("[ERROR] Operación no permitida: la venta no tiene productos.")
            return
        print("Calculando el total de la venta...")
        self.__inventario.confirmar_venta(venta)
        self.__resumen_venta(venta)

    def __resumen_venta(self, venta):
        self.__linea()
        print(f"  RESUMEN DE VENTA N.º {venta.get_codigo()}          Fecha: {venta.get_fecha()}")
        self.__linea()
        print(f"{'PRODUCTO':<28}{'CANT.':>5}{'P.UNIT.':>10}{'SUBTOTAL':>12}")
        self.__linea("-")
        for d in venta.get_detalles():
            nombre = (d.get_producto().get_marca() + " " + d.get_producto().get_modelo())[:27]
            print(f"{nombre:<28}{d.get_cantidad():>5}{d.get_precio_unitario():>10,.2f}{d.subtotal():>12,.2f}")
        self.__linea("-")
        print(f"{'Subtotal:':>45}{venta.subtotal():>11,.2f}")
        print(f"{'Descuento por volumen:':>45}{-venta.descuento():>11,.2f}")
        print(f"{'Base imponible:':>45}{venta.base_imponible():>11,.2f}")
        print(f"{'IGV (18%):':>45}{venta.igv():>11,.2f}")
        print(f"{'TOTAL A PAGAR:':>45}{venta.total():>11,.2f}")
        self.__linea("-")
        print("[OK] Venta registrada. El stock fue actualizado.")
        self.__linea()

    # ------------------------------------------------------------ HU-10
    def __kardex(self):
        p = self.__inventario.obtener(input("Código del producto: "))
        self.__linea()
        print(f"  KARDEX DEL PRODUCTO {p.get_codigo()}")
        print(f"  {p.get_marca()} {p.get_modelo()} ({p.categoria()})")
        self.__linea()
        if len(p.get_kardex()) == 0:
            print("El producto no tiene movimientos registrados.")
        else:
            print(f"{'FECHA':<11}{'TIPO':<9}{'REFERENCIA':<22}{'CANT.':>6}{'SALDO':>8}")
            self.__linea("-")
            for m in p.get_kardex():
                print(f"{m.get_fecha():<11}{m.get_tipo():<9}{m.get_referencia()[:21]:<22}"
                      f"{m.get_cantidad():>+6}{m.get_saldo():>8}")
        self.__linea("-")
        print(f"Stock actual: {p.get_stock()} unidades   Valor al costo: S/ {p.valor_al_costo():,.2f}")
        self.__linea()

    # ------------------------------------------------------------ HU-11
    def __conteo(self):
        self.__titulo("CONTEO FÍSICO Y AJUSTE DE STOCK")
        p = self.__inventario.obtener(input("Código del producto: "))
        print(f"  {p.get_marca()} {p.get_modelo()} ({p.categoria()}) | Stock en sistema: {p.get_stock()}")
        contado = self.__leer_entero("Stock contado físicamente: ", "el stock contado", 0)
        diferencia = contado - p.get_stock()
        self.__linea("-")
        print(f"Diferencia: {diferencia:+d} unidad(es) | Valorizada al costo: S/ {diferencia * p.get_costo():+,.2f}")
        if diferencia == 0:
            print("[OK] El stock del sistema coincide con el conteo. No se registra ajuste.")
            return
        if input("¿Confirma el ajuste de stock? (SI/NO): ").strip().upper() != "SI":
            print("[OK] Ajuste cancelado. El stock no cambió.")
            return
        self.__inventario.registrar_conteo(p.get_codigo(), contado)
        self.__linea("-")
        print(f"[OK] Ajuste registrado en el kardex. Nuevo stock de {p.get_codigo()}: {p.get_stock()}.")
        print(f"     Estado del producto: {p.estado_stock()}")

    # ------------------------------------------------------------ HU-19
    def __pedido(self):
        self.__titulo("REGISTRAR PEDIDO DE REPOSICIÓN")
        lineas = []
        while True:
            codigo = input("Código del producto (0 para finalizar): ").strip()
            if codigo == "0":
                break
            try:
                p = self.__inventario.obtener(codigo)
            except InventarioError as e:
                self.__mostrar_error(e)
                continue
            print(f"  {p.get_marca()} {p.get_modelo()} ({p.categoria()}) | Stock: {p.get_stock()} | "
                  f"En tránsito: {self.__inventario.unidades_en_transito(p)}")
            cantidad = self.__leer_entero("Cantidad pedida: ", "la cantidad", 1)
            lineas.append((p.get_codigo(), cantidad))
            print("[OK] Producto agregado al pedido.")
            print("")
        pedido = self.__inventario.registrar_pedido(lineas)
        self.__linea("-")
        print(f"Pedido {pedido.get_codigo()} | Fecha: {pedido.get_fecha()} | Estado: {pedido.get_estado()}")
        for linea in pedido.get_lineas():
            producto = linea.get_producto()
            nombre = (producto.get_marca() + " " + producto.get_modelo())[:24]
            print(f"  {producto.get_codigo():<8} {nombre:<24}{linea.get_cantidad():>3} u.   Costo: S/ {linea.costo():,.2f}")
        self.__linea("-")
        print("[OK] Pedido registrado. El stock no cambia hasta su recepción.")
        for linea in pedido.get_lineas():
            producto = linea.get_producto()
            print(f"     Unidades en tránsito de {producto.get_codigo()}: {self.__inventario.unidades_en_transito(producto)}.")
        self.__linea()

    def __recibir(self):
        self.__titulo("RECIBIR PEDIDO EN TRÁNSITO")
        pendientes = self.__inventario.pedidos_en_transito()
        if len(pendientes) == 0:
            print("No hay pedidos en tránsito.")
            return
        print("Pedidos en tránsito:")
        for pedido in pendientes:
            detalle = ""
            for linea in pedido.get_lineas():
                if detalle != "":
                    detalle = detalle + ", "
                detalle = detalle + f"{linea.get_producto().get_codigo()} x {linea.get_cantidad()} u."
            print(f"  {pedido.get_codigo()} | {pedido.get_fecha()} | {detalle}")
        self.__linea("-")
        codigo = input("Código del pedido a recibir: ")
        if input("¿Confirma la recepción del pedido? (SI/NO): ").strip().upper() != "SI":
            print("[OK] Recepción cancelada.")
            return
        pedido = self.__inventario.recibir_pedido(codigo)
        self.__linea("-")
        print(f"[OK] Pedido {pedido.get_codigo()} recibido. Entradas registradas en el kardex:")
        for linea in pedido.get_lineas():
            p = linea.get_producto()
            print(f"     {p.get_codigo()}  +{linea.get_cantidad()}  |  Nuevo stock: {p.get_stock()} unidades "
                  f"(estado: {p.estado_stock()})")
        print("     El pedido pasó al estado RECIBIDO.")
        self.__linea()

    # ------------------------------------------------------------ HU-12
    def __alertas(self):
        criticos = self.__inventario.productos_criticos()
        self.__titulo("ALERTAS DE STOCK CRÍTICO", "(stock menor o igual al mínimo de su categoría)")
        if len(criticos) == 0:
            print("No hay productos en estado crítico.")
            return
        print(f"{'CÓDIGO':<8} {'PRODUCTO':<26}{'STOCK':>5}{'MÍNIMO':>8}{'TRÁNSITO':>9}  ESTADO")
        self.__linea("-")
        con_pedido = ""
        cantidad_con_pedido = 0
        for p in criticos:
            transito = self.__inventario.unidades_en_transito(p)
            if transito > 0:
                cantidad_con_pedido = cantidad_con_pedido + 1
                if con_pedido != "":
                    con_pedido = con_pedido + ", "
                con_pedido = con_pedido + p.get_codigo()
            nombre = (p.get_marca() + " " + p.get_modelo())[:25]
            print(f"{p.get_codigo():<8} {nombre:<26}{p.get_stock():>5}{p.get_parametros().get_stock_minimo():>8}"
                  f"{transito:>9}  {p.estado_stock()}")
        self.__linea("-")
        print(f"Productos en estado crítico: {len(criticos)}")
        if cantidad_con_pedido > 0:
            print(f"Con pedido en tránsito: {cantidad_con_pedido} ({con_pedido})")
        self.__linea()

    # ------------------------------------------------------------ HU-13
    def __plan(self):
        self.__titulo("PLAN DE REPOSICIÓN")
        presupuesto = self.__leer_decimal("Ingrese el presupuesto de reposición (S/): ", "el presupuesto")
        plan = self.__inventario.generar_plan(presupuesto)
        self.__linea("-")
        if len(plan.get_lineas()) == 0:
            print("No se requiere reposición: no hay productos críticos sin cobertura de pedidos en tránsito.")
            return
        print(f"{'CÓDIGO':<8} {'PRODUCTO':<22}{'STOCK':>5}{'TRÁNS.':>8}{'OBJET.':>7}{'REPONER':>8}{'COSTO U.':>10}{'TOTAL':>10}")
        self.__linea("-")
        for linea in plan.get_lineas():
            p = linea.get_producto()
            nombre = (p.get_marca() + " " + p.get_modelo())[:21]
            print(f"{p.get_codigo():<8} {nombre:<22}{linea.get_stock_actual():>5}{linea.get_en_transito():>8}"
                  f"{linea.get_stock_objetivo():>7}{linea.get_cantidad_reponer():>8}{p.get_costo():>10,.2f}"
                  f"{linea.costo():>10,.2f}")
        self.__linea("-")
        print(f"{'Costo total de la reposición:':<67}{plan.costo_total():>12,.2f}")
        print(f"{'Presupuesto disponible:':<67}{presupuesto:>12,.2f}")
        if plan.cabe_en_presupuesto(presupuesto):
            print(f"{'Sobrante:':<67}{plan.sobrante(presupuesto):>12,.2f}")
            print("Resultado: presupuesto SUFICIENTE (True)")
        else:
            print(f"{'Faltante:':<67}{plan.faltante(presupuesto):>12,.2f}")
            print("Resultado: presupuesto INSUFICIENTE (False)")
        print("Cantidad a reponer = objetivo - (stock + unidades en tránsito)")
        self.__linea()


# =============================================================================
# SECCIÓN 7. DATOS DE EJEMPLO (no son datos reales de la tienda)
# =============================================================================
def cargar_datos_ejemplo(inventario):
    inventario.registrar_producto("Procesador", {"marca": "AMD", "modelo": "Ryzen 5 5600G", "costo": 520.00,
                                                 "stock": 15, "nucleos": 6, "frecuencia_ghz": 3.9, "socket": "AM4"})
    inventario.registrar_producto("Procesador", {"marca": "Intel", "modelo": "Core i5-12400F", "costo": 450.00,
                                                 "stock": 4, "nucleos": 6, "frecuencia_ghz": 2.5, "socket": "LGA1700"})
    inventario.registrar_producto("Placa madre", {"marca": "ASUS", "modelo": "Prime B550M-K", "costo": 400.00,
                                                  "stock": 8, "socket": "AM4", "chipset": "B550", "formato": "mATX"})
    inventario.registrar_producto("Placa madre", {"marca": "ASUS", "modelo": "Prime A320M-K", "costo": 280.00,
                                                  "stock": 0, "socket": "AM4", "chipset": "A320", "formato": "mATX"})
    inventario.registrar_producto("Memoria RAM", {"marca": "Kingston", "modelo": "Fury Beast", "costo": 150.00,
                                                  "stock": 4, "capacidad_gb": 16, "tipo": "DDR5", "velocidad_mhz": 5200})
    inventario.registrar_producto("Gabinete", {"marca": "Aerocool", "modelo": "Cylon Mini", "costo": 170.00,
                                               "stock": 3, "formato": "mATX", "color": "Negro"})
    inventario.registrar_producto("Periférico", {"marca": "Logitech", "modelo": "G203 Lightsync", "costo": 80.00,
                                                 "stock": 22, "tipo": "Mouse", "conectividad": "USB"})
    inventario.registrar_producto("Periférico", {"marca": "Redragon", "modelo": "Kumara K552", "costo": 110.00,
                                                 "stock": 7, "tipo": "Teclado", "conectividad": "USB"})
    return inventario


# =============================================================================
# SECCIÓN 8. PRUEBAS DE LOS MÉTODOS DE NEGOCIO (casos PB-01 a PB-22 del informe)
# Cada caso compara el resultado obtenido con el esperado, calculado a mano con
# las reglas de negocio (RN). Las excepciones se comprueban con try...except.
# =============================================================================
class Verificador:
    def __init__(self):
        self.__pasaron = 0
        self.__fallaron = 0

    def comprobar(self, caso, descripcion, obtenido, esperado):
        if obtenido == esperado:
            self.__pasaron = self.__pasaron + 1
            print(f"[PASÓ]  {caso}  {descripcion}")
        else:
            self.__fallaron = self.__fallaron + 1
            print(f"[FALLÓ] {caso}  {descripcion}")
            print(f"        obtenido: {obtenido}")
            print(f"        esperado: {esperado}")

    def get_pasaron(self):
        return self.__pasaron

    def get_fallaron(self):
        return self.__fallaron


def inventario_de_prueba():
    """Inventario con los datos de ejemplo; las alertas no se imprimen durante las pruebas."""
    return cargar_datos_ejemplo(Inventario(AlertaStockCritico(mostrar=False)))


def escenario_reposicion(inv):
    """Replica el hilo de las pantallas: ingreso de 20 RAM-001, venta (4 RAM-001 y 2 PER-001) y conteo de PER-002."""
    inv.registrar_ingreso("RAM-001", 20, "F001-0457")
    inv.registrar_venta([("RAM-001", 4), ("PER-001", 2)])
    inv.registrar_conteo("PER-002", 6)
    return inv


def cantidades_del_plan(plan):
    """Devuelve un diccionario {código: cantidad a reponer} del plan."""
    cantidades = {}
    for linea in plan.get_lineas():
        cantidades[linea.get_producto().get_codigo()] = linea.get_cantidad_reponer()
    return cantidades


def ejecutar_pruebas():
    v = Verificador()
    print("=" * 68)
    print("  PRUEBAS DE LOS MÉTODOS DE NEGOCIO")
    print("=" * 68)

    # --- RN-01 y RN-02: precio de venta y estado del stock
    p = Procesador("PRO-001", "AMD", "Ryzen 5 5600G", 520.00, 15, 6, 3.9, "AM4")
    v.comprobar("PB-01", "precio_venta() de Procesador (costo 520, margen 12 %)", p.precio_venta(), 582.40)
    p = MemoriaRAM("RAM-001", "Kingston", "Fury Beast", 150.00, 4, 16, "DDR5", 5200)
    v.comprobar("PB-02", "precio_venta() de MemoriaRAM (costo 150, margen 18 %)", p.precio_venta(), 177.00)
    p = Periferico("PER-001", "Logitech", "G203", 80.00, 22, "Mouse", "USB")
    v.comprobar("PB-03", "precio_venta() de Periferico (costo 80, margen 30 %)", p.precio_venta(), 104.00)
    estados = []
    for stock in [8, 9, 16, 17]:
        ram = MemoriaRAM("RAM-009", "X", "Y", 100, stock, 8, "DDR4", 3200)
        estados.append(ram.estado_stock())
    v.comprobar("PB-04", "estado_stock() de MemoriaRAM (mínimo 8) con stock 8, 9, 16 y 17",
                estados, [ESTADO_CRITICO, ESTADO_BAJO, ESTADO_BAJO, ESTADO_OPTIMO])
    gab = Gabinete("GAB-009", "X", "Y", 100, 3, "ATX", "Negro")
    v.comprobar("PB-05", "estado_stock() de Gabinete (mínimo 4) con stock 3", gab.estado_stock(), ESTADO_CRITICO)

    # --- RN-04 y RN-05: ventas
    inv = inventario_de_prueba()
    venta = inv.nueva_venta()
    venta.agregar_detalle(inv.obtener("RAM-001"), 4)
    venta.agregar_detalle(inv.obtener("PER-001"), 2)
    v.comprobar("PB-06", "venta con descuento: subtotal, descuento, base, IGV y total",
                (venta.subtotal(), venta.descuento(), venta.base_imponible(), venta.igv(), venta.total()),
                (916.00, 56.64, 859.36, 154.68, 1014.04))
    venta = inv.nueva_venta()
    venta.agregar_detalle(inv.obtener("PRO-001"), 1)
    v.comprobar("PB-07", "venta sin descuento: descuento, base, IGV y total",
                (venta.descuento(), venta.base_imponible(), venta.igv(), venta.total()),
                (0.0, 582.40, 104.83, 687.23))
    inv = inventario_de_prueba()
    resultado = "no lanzó excepción"
    try:
        inv.registrar_venta([("PER-001", 30)])
    except StockInsuficienteError as e:
        resultado = ("StockInsuficienteError", "solo hay 22 unidades" in e.get_mensaje(), inv.obtener("PER-001").get_stock())
    v.comprobar("PB-08", "venta de 30 con stock 22 (RN-03): rechazada y el stock no cambia",
                resultado, ("StockInsuficienteError", True, 22))

    # --- RN-06, RN-07, RN-10: movimientos
    inv = inventario_de_prueba()
    inv.registrar_ingreso("RAM-001", 20, "F001-0457")
    ram = inv.obtener("RAM-001")
    ultimo = ram.get_kardex()[-1]
    v.comprobar("PB-09", "ingreso de 20 a RAM-001 (stock 4): stock, kardex y estado",
                (ram.get_stock(), ultimo.get_tipo(), ultimo.get_cantidad(), ultimo.get_saldo(),
                 ultimo.get_referencia(), ram.estado_stock()),
                (24, MOV_ENTRADA, 20, 24, "F001-0457", ESTADO_OPTIMO))
    inv = inventario_de_prueba()
    errores = 0
    for cantidad in [0, -5, "abc"]:
        try:
            inv.registrar_ingreso("RAM-001", cantidad, "X")
        except DatoInvalidoError:
            errores = errores + 1
    v.comprobar("PB-10", "ingreso con cantidad 0, -5 y 'abc': 3 errores y el stock no cambia",
                (errores, inv.obtener("RAM-001").get_stock()), (3, 4))
    inv = inventario_de_prueba()
    marcas = []
    for producto in inv.buscar_por_texto("Kingston"):
        marcas.append(producto.get_codigo())
    gabinetes = []
    for producto in inv.buscar_por_categoria("Gabinete"):
        gabinetes.append(producto.get_codigo())
    no_existe = "no lanzó excepción"
    try:
        inv.obtener("XYZ-999")
    except ProductoNoEncontradoError:
        no_existe = "ProductoNoEncontradoError"
    v.comprobar("PB-11", "obtener(), buscar_por_texto() y buscar_por_categoria()",
                (inv.obtener("PRO-001").get_codigo(), marcas, gabinetes, no_existe),
                ("PRO-001", ["RAM-001"], ["GAB-001"], "ProductoNoEncontradoError"))
    inv = inventario_de_prueba()
    per = inv.obtener("PER-002")
    costo = per.get_costo()
    diferencia = inv.registrar_conteo("PER-002", 6)
    v.comprobar("PB-12", "conteo de PER-002 (sistema 7, contado 6): diferencia y ajuste",
                (diferencia, diferencia * costo, per.get_kardex()[-1].get_tipo(), per.get_stock()),
                (-1, -110.00, MOV_AJUSTE, 6))

    # --- RN-08 y RN-12: reposición con pedidos en tránsito
    inv = escenario_reposicion(inventario_de_prueba())
    plan = inv.generar_plan(5000.00)
    v.comprobar("PB-13", "plan sin pedidos en tránsito: costo y faltante",
                (cantidades_del_plan(plan), plan.costo_total(), plan.cabe_en_presupuesto(5000.00), plan.faltante(5000.00)),
                ({"GAB-001": 9, "PER-002": 12, "PLM-002": 9}, 5370.00, False, 370.00))
    inv = escenario_reposicion(inventario_de_prueba())
    inv.registrar_pedido([("GAB-001", 5)])
    plan = inv.generar_plan(5000.00)
    v.comprobar("PB-14", "plan con 5 unidades de GAB-001 en tránsito: costo y sobrante",
                (cantidades_del_plan(plan)["GAB-001"], plan.costo_total(), plan.cabe_en_presupuesto(5000.00),
                 plan.sobrante(5000.00)),
                (4, 4520.00, True, 480.00))
    inv = escenario_reposicion(inventario_de_prueba())
    inv.registrar_pedido([("GAB-001", 9)])
    plan = inv.generar_plan(5000.00)
    v.comprobar("PB-15", "tránsito que cubre el objetivo: GAB-001 no aparece en el plan",
                "GAB-001" in cantidades_del_plan(plan), False)
    inv = escenario_reposicion(inventario_de_prueba())
    pedido = inv.registrar_pedido([("GAB-001", 5)])
    gab = inv.obtener("GAB-001")
    antes = (gab.get_stock(), inv.unidades_en_transito(gab))
    inv.recibir_pedido(pedido.get_codigo())
    ultimo = gab.get_kardex()[-1]
    v.comprobar("PB-16", "recibir PED-001: entrada en el kardex, stock y estado del pedido",
                (antes, gab.get_stock(), ultimo.get_tipo(), ultimo.get_cantidad(), ultimo.get_referencia(),
                 pedido.get_estado(), inv.unidades_en_transito(gab)),
                ((3, 5), 8, MOV_ENTRADA, 5, "PED-001", PEDIDO_RECIBIDO, 0))
    resultado = "no lanzó excepción"
    try:
        inv.recibir_pedido(pedido.get_codigo())
    except OperacionNoPermitidaError:
        resultado = ("OperacionNoPermitidaError", gab.get_stock())
    v.comprobar("PB-17", "recibir un pedido ya recibido: error y el stock no cambia",
                resultado, ("OperacionNoPermitidaError", 8))

    # --- patrones de diseño
    inv = Inventario(AlertaStockCritico(mostrar=False))
    a = inv.registrar_producto("Gabinete", {"marca": "A", "modelo": "Uno", "costo": 100, "stock": 5,
                                            "formato": "ATX", "color": "Negro"})
    b = inv.registrar_producto("Gabinete", {"marca": "B", "modelo": "Dos", "costo": 100, "stock": 7,
                                            "formato": "ATX", "color": "Negro"})
    alertas = inv.get_observador().get_alertas()
    inv.registrar_venta([(a.get_codigo(), 1)])
    despues_de_a = len(alertas)
    inv.registrar_venta([(b.get_codigo(), 1)])
    v.comprobar("PB-18", "Observer: alerta si la venta deja stock crítico (4) y no si deja 6",
                (despues_de_a, len(alertas)), (1, 1))
    datos = {"codigo": "RAM-009", "marca": "X", "modelo": "Y", "costo": 100, "stock": 1,
             "capacidad_gb": 8, "tipo": "DDR4", "velocidad_mhz": 3200}
    creado = ProductoFactory().crear("memoria ram", datos)
    resultado = "no lanzó excepción"
    try:
        ProductoFactory().crear("monitor", datos)
    except DatoInvalidoError:
        resultado = "DatoInvalidoError"
    v.comprobar("PB-19", "Factory: 'memoria ram' crea una MemoriaRAM y 'monitor' es rechazada",
                (creado.categoria(), resultado), ("Memoria RAM", "DatoInvalidoError"))
    resultado = "se pudo instanciar"
    try:
        Producto()
    except TypeError:
        resultado = "TypeError"
    v.comprobar("PB-20", "Producto es una clase abstracta y no se puede instanciar", resultado, "TypeError")
    inv = inventario_de_prueba()
    politica = DescuentoPorVolumen()
    ram = inv.obtener("RAM-001")
    v.comprobar("PB-21", "Strategy: descuento por volumen con 3 y con 4 memorias RAM",
                (politica.calcular(ram, 3, 531.00), politica.calcular(ram, 4, 708.00)), (0.0, 56.64))
    errores = 0
    for presupuesto in [0, "abc"]:
        try:
            inv.generar_plan(presupuesto)
        except DatoInvalidoError:
            errores = errores + 1
    v.comprobar("PB-22", "plan de reposición con presupuesto 0 y 'abc': 2 errores", errores, 2)

    print("-" * 68)
    print(f"Resultado: {v.get_pasaron() + v.get_fallaron()} pruebas | "
          f"{v.get_pasaron()} pasaron | {v.get_fallaron()} fallaron")
    print("=" * 68)


# =============================================================================
# SECCIÓN 9. PROGRAMA PRINCIPAL
# =============================================================================
def principal():
    while True:
        print("=" * 68)
        print("   LA BRUJA STORE S.R.L. - CONTROL DE INVENTARIO")
        print("=" * 68)
        print("1. Ejecutar el sistema de inventario")
        print("2. Ejecutar las pruebas de los métodos de negocio")
        print("0. Salir")
        print("-" * 68)
        opcion = input("Seleccione una opción: ").strip()
        if opcion == "1":
            inventario = cargar_datos_ejemplo(Inventario())
            MenuConsola(inventario).ejecutar()
        elif opcion == "2":
            ejecutar_pruebas()
        elif opcion == "0":
            print("Hasta pronto.")
            break
        else:
            print("[ERROR] Opción no válida. Intente nuevamente.")


if __name__ == "__main__":
    principal()
