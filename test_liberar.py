"""
Logica del script
1. detectar las solicitudes de liberacion
    - teams
    - correo
    - automatico a cierta hora
2. abrir app de "SAP GUI"
3. login con mi usuario
4. abrir transaccion "ME28"
5. decidir si liberar todo o un documento en especifico 
6. completar campos
    - codigo de liberacion = ZC
    - alcance de la lista = ALV
    - opcional: N° documento
7. ejecutar
8. mapear cuantas lineas se deben liberar
9. revisar cuales superan cierto umbral de monto
10. liberar aquellas lineas que esten bajo el umbral de monto
11. cerrar todo
"""
import win32com.client
import sys

################################################
# variables
documento = False
umbral_precio = 10000000
################################################

SapGuiAuto = win32com.client.GetObject("SAPGUI")
application = SapGuiAuto.GetScriptingEngine
connection = application.Children(0)
session = connection.Children(0)

# Abrir transacción
session.StartTransaction("ME28")

#completar campos
session.findById("wnd[0]/usr/ctxtP_FRGCO").text = "ZC"
session.findById("wnd[0]/usr/ctxtLISTU").text = "alv"
if documento:
    session.findById("wnd[0]/usr/ctxtS_EBELN-LOW").text = "4209722320"

# Ejecutar
session.findById("wnd[0]").sendVKey(8)

mensaje = session.findById("wnd[0]/sbar").Text
mensaje_type = session.findById("wnd[0]/sbar").MessageType

if mensaje_type == "S" and mensaje == "No existe ningún documento de compras adecuado":
    # terminar
    print(mensaje)
    # interrumpir, por ahora con el fin del script
    print("Terminando")
    sys.exit()

# print(mensaje_type)
# mensaje "No existe ningún documento de compras adecuado"

# session.findById("wnd[0]/tbar[1]/btn[8]").press()


# mapear lineas totales
mygrid = session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell")
totalRows = mygrid.RowCount
print(f"Total de liberaciones pendientes: {totalRows}")

filasliberar = []

for i in range(0, totalRows):
    # extraer valor precio neto por cada fila
    precioNeto = session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell").GetCellValue(i, "NETPR")
    precioNeto = int(precioNeto.replace(".", ""))
    print(f"Fila: {i}, Precio Neto: {precioNeto}")
    # print(type(precioNeto))
    if precioNeto < umbral_precio:
        filasliberar.append(i)

print(f"Filas a liberar: {filasliberar}")

sys.exit()

# NETPR valor 
# rowValue = session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell").GetCellValue(0, "MATNR")
# session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell").currentCellColumn = "NETPR"


# TODO: liberar y capturar el mensaje despues de cada liberacion para seguir con la siguiente
# session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell").currentCellColumn = "ICON_RELEASE"
# session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell").selectedRows = "0"
# session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell").clickCurrentCell