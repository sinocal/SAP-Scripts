"""
- hay que preguntar primero cual es el documento a liberar (esta Tx se usa solo para casos particulares)
- se usa la transaccion ME29N
- revisar si ya esta liberado por logistica, en caso de no estar liberado no continuar
- cambiar al pedido en cuestion ingrsado por el usuario
- hacer la secuencia de pasar a mensajes
- revisar la lista de mensajes para agregar uno nuevo
- agregar la secuencia NEU, EDI, PR, 1000, ES
- seleccionar la fila recien agregada y pasar a "Datos adicionales"
- cambiar la modalidad de envio a "Enviar inmediatamente (al grabar la aplicacion)"
- grabar, volver y validar
"""

import funciones as f
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("-d", "--documento", required=True, help="documento de compras")
parser.add_argument("-m", "--maximize", required=False, default="false", help="documento de compras")
# ejemplo 4209777610
args = parser.parse_args()


if __name__ == "__main__":
    print("Iniciando proceso de liberacion por mensaje en la transaccion ME29N")
    n_documento = args.documento
    maximize = args.maximize.lower() == "true"

    # abrir SAP desde 0
    f.abrir_sap()

    flag_fin = f.liberar_mensaje(n_documento, maximize=maximize)

    if flag_fin:
        # entrar a la transaccion y cerrar
        f.cerrar_sap()
    else:
        print("No se liberó el pedido!! Revisar")
        # hacer que la ventana de sap se ponga en primer plano para asegurar se revise el pedido
