"""
Logica del script
1. detectar las solicitudes de liberacion
    - teams
    - correo
    - automatico a cierta hora
//2. abrir app de "SAP GUI"
//3. login con mi usuario
//4. abrir transaccion "ME28"
//5. decidir si liberar todo o un documento en especifico 
//6. completar campos
//    - codigo de liberacion = ZC
//    - alcance de la lista = ALV
//    - opcional: N° documento
//7. ejecutar
//8. mapear cuantas lineas se deben liberar
//9. revisar cuales superan cierto umbral de monto
//10. liberar aquellas lineas que esten bajo el umbral de monto
//11. cerrar todo
"""

# TODO: en caso de encontrar un documento que no debe ser liberado saltar a la linea siguiente, porque actualemente libera la primera linea siempre para evitar errores de desplazamiento


import funciones as f
import time
import argparse
import sys

parser = argparse.ArgumentParser()
parser.add_argument("-d", "--documento", required=False, help="documento de compras")
parser.add_argument("-m", "--maximize", required=False, default="false", help="documento de compras")
# ejemplo 4209722320
args = parser.parse_args()


if __name__ == "__main__":
    # This code only runs if the script is executed directly
    print("Iniciando proceso de liberacion de calzadas en la transaccion ME28")
    n_documento = args.documento
    maximize = args.maximize.lower() == "true"
    # print(maximize==False, "arg")

    #abrir SAP desde 0
    f.abrir_sap()
    # TODO: mejorar el inicio de sap gui, abrir si no está abierto 
    # TODO: cerrar solo la venta de la sesion no la de la app para futuras operaciones 
    flag_fin = f.liberar(n_documento, maximize=maximize)

    if flag_fin:
        # entrar a la transaccion y cerrar
        f.cerrar_sap()
    else:
        print("No se liberaron todos los pedidos!! Revisar")
        # hacer que la ventana de sap se ponga en primer plano para asegurar se liberen los pedidos faltantes que no cumplen la regla

