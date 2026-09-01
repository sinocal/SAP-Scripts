import win32com.client
import win32gui
import win32con
import sys
import subprocess
import time


def abrir_sap():
    try:
        SapGuiAuto = win32com.client.GetObject("SAPGUI")
    except:
        subprocess.Popen("C://Program Files//SAP//FrontEnd//SAPGUI//saplogon.exe")
        for _ in range(30):
            try:
                SapGuiAuto = win32com.client.GetObject("SAPGUI")
                # SapGuiAuto.WindowState = -4140
                break
            except:
                time.sleep(1)
        else:
            raise Exception("SAP Logon no inició correctamente")
    else:
        SapGuiAuto = win32com.client.GetObject("SAPGUI")

    hwnd_logon = win32gui.FindWindow(None, "SAP Logon 800")
    win32gui.ShowWindow(hwnd_logon, win32con.SW_SHOWMINIMIZED)

    # subprocess.Popen("C://Program Files//SAP//FrontEnd//SAPGUI//saplogon.exe")
    # SapGuiAuto = win32com.client.GetObject("SAPGUI")

    application = SapGuiAuto.GetScriptingEngine
    conn_name = "01. ERP EHP8 Produccion"
    connection = application.OpenConnection(conn_name, True)

    # time.sleep(5)

def cerrar_sap():
    time.sleep(1) # TODO: revisar si sirve de algo
    SapGuiAuto = win32com.client.GetObject("SAPGUI")
    application = SapGuiAuto.GetScriptingEngine
    connection = application.Children(0)
    session = connection.Children(0)
    try:
        session.findById("wnd[0]").close()

        if session.Children.Count > 1:
            session.findById("wnd[1]/usr/btnSPOP-OPTION1").press()

    except Exception as e:
        print(e)
    
    # cerrar sap logon - ya no se recomienda usarlo para hacer mas rapida la apertura de nuevos casos a futuro 
    # subprocess.run(["taskkill", "/IM", "saplogon.exe", "/F"],check=False)

def liberar(n_documento, umbral_precio = 10000000, maximize=False):
    # abrir SAP
    # print(maximize)
    SAP_session = MiSessionSAP(maximize)
    # print(maximize)
    # Abrir transaccion, cerrar script en caso de que no haya un documento valido o no hayan documentos para liberar
    if not SAP_session.prep_tx_ME28(n_documento):
        sys.exit()
    
    # contar el total de filas
    total_filas, mygrid = SAP_session.contar_filas()
    
    flag_fin = liberar_documentos(total_filas, mygrid, umbral_precio) # libera la sabana completa, pasa al siguiente en caso de no cumplir con el umbral

    if not flag_fin:
        SAP_session.session.findById("wnd[0]").maximize()

    return flag_fin

class MiSessionSAP:
    def __init__(self, maximize=False):
        SapGuiAuto = win32com.client.GetObject("SAPGUI")
        application = SapGuiAuto.GetScriptingEngine
        connection = application.Children(0)
        self.session = connection.Children(0)
        # TODO: Agregar un parametro para defar por defecto el minimizar y como opcional el que se muestre en la pantalla
        if not maximize:
            self.session.findById("wnd[0]").iconify()

    def prep_tx_ME28(self, n_documento):

        documento = bool(n_documento)
        # Abrir transaccion
        self.session.StartTransaction("ME28")

        # completar campos
        self.session.findById("wnd[0]/usr/ctxtP_FRGCO").text = "ZC"
        self.session.findById("wnd[0]/usr/ctxtLISTU").text = "alv"
        if documento:
            self.session.findById("wnd[0]/usr/ctxtS_EBELN-LOW").text = n_documento

        # Ejecutar
        self.session.findById("wnd[0]").sendVKey(8)

        # revisar si hay registros para liberar 
        mensaje = self.session.findById("wnd[0]/sbar").Text
        mensaje_type = self.session.findById("wnd[0]/sbar").MessageType

        print(mensaje)
        
        if mensaje_type == "S" and mensaje == "No existe ningún documento de compras adecuado":
            # terminar
            # print(mensaje)
            # interrumpir, por ahora con el fin del script
            # print("Terminando")
            # sys.exit()
            cerrar_sap()
            return False
        elif False:
            # TODO: agregar caso en que no se pasa un documento y no hayan pedidos para liberar
            return False
        else:
            return True
        
    def contar_filas(self):
        mygrid = self.session.findById("wnd[0]/usr/cntlGRID1/shellcont/shell")
        totalRows = mygrid.RowCount
        print(f"Total de liberaciones pendientes: {totalRows}")

        return totalRows, mygrid

    def prep_tx_ME29N(self, n_documento):
        # Abrir transaccion
        self.session.StartTransaction("ME29N")

        # abrir dialogo "Otro pedido" e ingresar el documento
        self.session.findById("wnd[0]/mbar/menu[0]/menu[0]").select()
        self.session.findById("wnd[1]/usr/subSUB0:SAPLMEGUI:0003/ctxtMEPO_SELECT-EBELN").text = n_documento
        self.session.findById("wnd[1]/usr/subSUB0:SAPLMEGUI:0003/ctxtMEPO_SELECT-EBELN").caretPosition = len(n_documento)
        self.session.findById("wnd[1]").sendVKey(0)

        # revisar si el pedido cargo correctamente
        mensaje = self.session.findById("wnd[0]/sbar").Text
        mensaje_type = self.session.findById("wnd[0]/sbar").MessageType

        print(n_documento)
        print(mensaje)

        if mensaje_type in ("E", "A"):
            return False
        else:
            return True

    def estado_liberacion(self):
        # cambiar a la pestaña de "estrategia de liberacion"
        self.session.findById("wnd[0]/usr/subSUB0:SAPLMEGUI:0010/subSUB1:SAPLMEVIEWS:1100/subSUB2:SAPLMEVIEWS:1200/subSUB1:SAPLMEGUI:1102/tabsHEADER_DETAIL/tabpTABHDT13").select()

        # revisar la tabla de liberaciones
        grid_liberaciones = self.session.findById("wnd[0]/usr/subSUB0:SAPLMEGUI:0010/subSUB1:SAPLMEVIEWS:1100/subSUB2:SAPLMEVIEWS:1200/subSUB1:SAPLMEGUI:1102/tabsHEADER_DETAIL/tabpTABHDT13/ssubTABSTRIPCONTROL2SUB:SAPLMERELVI:1100/cntlRELEASE_INFO/shellcont/shell")
        cell_value = grid_liberaciones.GetCellValue(0,"ICON")

        status_lib_log = grid_liberaciones.GetCellValue(0,"ICON")
        status_lib_pric = grid_liberaciones.GetCellValue(1,"ICON")

        print(f"Estado Logistica: {status_lib_log}")
        print(f"Estado Pricing: {status_lib_pric}")

        # if status_lib_log == "@01\QLiberación efectuada@" and status_lib_pric == "@5D\QEs posible liberar@":
        if "Liberación efectuada" in status_lib_log and "Es posible liberar" in status_lib_pric:
            # *es posible liberar
            return 2
                # return "liberar ZC"
        elif "Liberación efectuada" in status_lib_log and "Liberación efectuada" in status_lib_pric:
            # *liberacion OK
            return 1
                # return "liberacion correcta"
        else:
            # *algun otro caso
            return 0
            # return "revisar"

        # return True cuando es posible liberar, esto pasa solo cuando logistica esta liberado y pricing no
        # return "Liberación efectuada" in status_lib_log and "Es posible liberar" in status_lib_pric
        
        # if "Es posible liberar" in status_lib_log and "Es posible liberar" in status_lib_pric:

    def agregar_mensaje(self):
        base_header = "wnd[0]/usr/subSUB0:SAPLMEGUI:0010/subSUB1:SAPLMEVIEWS:1100/subSUB2:SAPLMEVIEWS:1200/subSUB1:SAPLMEGUI:1102/tabsHEADER_DETAIL"
        self.session.findById(f"{base_header}/tabpTABHDT8").select()
        self.session.findById(f"{base_header}/tabpTABHDT13").select()
        self.session.findById("wnd[0]/mbar/menu[2]/menu[0]").select()
        
        nom_tbl_msg = "wnd[0]/usr/tblSAPDV70ATC_NAST3"
        tabla_msg = self.session.findById(f"{nom_tbl_msg}")
        total_filas_mensajes = tabla_msg.RowCount
        filas_visibles = tabla_msg.VisibleRowCount
        print(f"Filas visibles: {filas_visibles}, Filas Cargadas: {total_filas_mensajes}")

        for i in range(total_filas_mensajes):
            # print(i)
            val_clas_msg = self.session.findById(f"{nom_tbl_msg}/ctxtDNAST-KSCHL[1,{i}]").text
            # print(f"Mensaje: {val_clas_msg}, es vacio? {val_clas_msg == ''}")
            if val_clas_msg == '':
                fila_msg = i
                break
            if i == 9:
                tabla_msg.VerticalScrollbar.Position = 10

        print(f"Fila nuevo mensaje: {fila_msg}")

        # agregar mensaje nuevo
        # self.session.findById("wnd[0]/mbar/menu[2]/menu[0]").select()

        self.session.findById(f"{nom_tbl_msg}/ctxtDNAST-KSCHL[1,{fila_msg}]").text = "NEU"
        self.session.findById(f"{nom_tbl_msg}/cmbNAST-NACHA[3,{fila_msg}]").key = "6"
        self.session.findById(f"{nom_tbl_msg}/ctxtDNAST-PARVW[4,{fila_msg}]").text = "PR"
        self.session.findById(f"{nom_tbl_msg}/ctxtDV70A-PARNR12[5,{fila_msg}]").text = "1000"
        self.session.findById(f"{nom_tbl_msg}/ctxtNAST-SPRAS[6,{fila_msg}]").text = "ES"
        # self.session.findById(f"{nom_tbl_msg}/ctxtDNAST-KSCHL[1,{fila_msg}]").setFocus()

        # seleccionar la fila recien agregada y pasar a "Datos adicionales"
        self.session.findById(f"{nom_tbl_msg}").getAbsoluteRow(fila_msg).selected = True
        self.session.findById("wnd[0]/tbar[1]/btn[5]").press()
    
        # # cambiar la modalidad de envio a "Enviar inmediatamente (al grabar la aplicacion)"
        self.session.findById("wnd[0]/usr/cmbNAST-VSZTP").key = "4"
        # self.session.findById("wnd[0]/tbar[0]/btn[0]").press()

        # # grabar y volver
        self.session.findById("wnd[0]/tbar[0]/btn[3]").press() #volver
        # self.session.findById("wnd[0]/tbar[0]/btn[3]").press() #volver

        time.sleep(5)

        # self.session.findById("wnd[0]/tbar[0]/btn[11]").press() # ! grabar

        # TODO: agregar return de liberacion exitosa para cerrar sap
        # return False
        try:
            # *probar si grabar funciona
            self.session.findById("wnd[0]/tbar[0]/btn[11]").press() # ! grabar
            # pass
        except Exception as e:
            print(e)
            return False
        else:
            return True

    def validar_liberacion(self):
        base_header = "wnd[0]/usr/subSUB0:SAPLMEGUI:0010/subSUB1:SAPLMEVIEWS:1100/subSUB2:SAPLMEVIEWS:1200/subSUB1:SAPLMEGUI:1102/tabsHEADER_DETAIL"
        self.session.findById(f"{base_header}/tabpTABHDT8").select()

        base_item = "wnd[0]/usr/subSUB0:SAPLMEGUI:0010/subSUB2:SAPLMEVIEWS:1100/subSUB2:SAPLMEVIEWS:1200/subSUB1:SAPLMEGUI:1211/tblSAPLMEGUITC_1211"
        self.session.findById(f"{base_item}/btnMEPO1211-STATUSICON[0,0]").setFocus()
        self.session.findById(f"{base_item}/btnMEPO1211-STATUSICON[0,0]").press()

        self.session.findById(f"{base_item}/txtMEPO1211-EBELP[1,0]").setFocus()
        self.session.findById(f"{base_item}/txtMEPO1211-EBELP[1,0]").caretPosition = 2

        self.session.findById("wnd[0]/mbar/menu[2]/menu[0]").select()

        self.session.findById("wnd[0]/tbar[0]/btn[3]").press()
        self.session.findById("wnd[0]/tbar[0]/btn[3]").press()

def liberar_mensaje(n_documento, maximize=False):
    # abrir SAP
    SAP_session = MiSessionSAP(maximize)

    # Abrir transaccion ME29N sobre el pedido indicado
    if not SAP_session.prep_tx_ME29N(n_documento):
        # sys.exit() # descomentar en version de produccion
        print("Error al cargar el pedido")
    # SAP_session.prep_tx_ME29N(n_documento)

    # TODO: revisar porque está duplicando mensajes, uno queda bien y el otro con errorpero el pedido si se libera
    # estado_liberacion = SAP_session.estado_liberacion()
    # SAP_session.agregar_mensaje()
    # return True
    # return False
    return SAP_session.agregar_mensaje()

    # if estado_liberacion == 0:
    #     print("El pedido no se puede liberar, revisar!!")
    #     return False
    # elif estado_liberacion == 1:
    #     print("Liberacion correcta")
    #     return True
    # elif estado_liberacion == 2:
    #     if SAP_session.agregar_mensaje():
    #         return SAP_session.estado_liberacion() == 1 
    #     else:
    #         print("Revisar")
    #         return False

def liberar_documentos(total_filas, mygrid, umbral_precio):
    fila = 0
    liberados = 0
    for _ in range(total_filas):
        # print('Liberar: ', fila)
        precioNeto = mygrid.GetCellValue(fila, "NETPR")
        precioNeto = int(precioNeto.replace(".", ""))

        if precioNeto >= umbral_precio:
            fila += 1
        else:
            # liberar el primer item de la lista hasta que se acabe la lista
            mygrid.setCurrentCell(fila,"ICON_RELEASE")
            mygrid.selectedRows = str(fila)
            # mygrid.clickCurrentCell()
            # TODO: agregar excepcion para manejar los errores cuando alguien tenga tomado el documento
            try:
                mygrid.clickCurrentCell()
            except Exception as e:
                print(e)

            liberados += 1

    print(f"Pedidos liberados: {liberados}")
    return fila == 0