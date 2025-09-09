#!/usr/bin/env python3
"""
Agenda de contactos simple usando SQLite y Python.
Interfaz de consola (CLI) con funcionalidades CRUD.
"""

import sqlite3
from typing import Optional, List, Dict

DB_NAME = "contacts.db"

def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Devuelve una conexión SQLite. Usa DB_NAME si no se pasa db_path."""
    path = db_path or DB_NAME
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row  # permite acceder por nombre de columna
    return conn

def create_table(conn: Optional[sqlite3.Connection] = None) -> None:
    """Crea la tabla contacts si no existe. Si no se pasa conn, crea una temporal."""
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    conn.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT
    );
    """)
    conn.commit()
    if close:
        conn.close()

def add_contact(name: str, phone: str, email: str, conn: Optional[sqlite3.Connection] = None) -> int:
    """Añade un contacto y devuelve su id."""
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    cur = conn.execute(
        "INSERT INTO contacts (name, phone, email) VALUES (?, ?, ?)",
        (name.strip(), phone.strip(), email.strip())
    )
    conn.commit()
    last_id = cur.lastrowid
    if close:
        conn.close()
    return last_id

def list_contacts(conn: Optional[sqlite3.Connection] = None) -> List[Dict]:
    """Devuelve lista de contactos (cada uno como dict)."""
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    cur = conn.execute("SELECT id, name, phone, email FROM contacts ORDER BY name")
    rows = cur.fetchall()
    result = [dict(r) for r in rows]
    if close:
        conn.close()
    return result

def search_contacts(query: str, conn: Optional[sqlite3.Connection] = None) -> List[Dict]:
    """Busca por nombre, teléfono o email (LIKE %query%)."""
    q = f"%{query}%"
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    cur = conn.execute(
        "SELECT id, name, phone, email FROM contacts WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY name",
        (q, q, q)
    )
    rows = cur.fetchall()
    result = [dict(r) for r in rows]
    if close:
        conn.close()
    return result

def get_contact(contact_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict]:
    """Devuelve un contacto por id o None si no existe."""
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    cur = conn.execute("SELECT id, name, phone, email FROM contacts WHERE id = ?", (contact_id,))
    row = cur.fetchone()
    if close:
        conn.close()
    return dict(row) if row else None

def update_contact(contact_id: int, name: str, phone: str, email: str, conn: Optional[sqlite3.Connection] = None) -> bool:
    """Actualiza los datos de un contacto. Devuelve True si afectó alguna fila."""
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    cur = conn.execute(
        "UPDATE contacts SET name = ?, phone = ?, email = ? WHERE id = ?",
        (name.strip(), phone.strip(), email.strip(), contact_id)
    )
    conn.commit()
    affected = cur.rowcount
    if close:
        conn.close()
    return affected > 0

def delete_contact(contact_id: int, conn: Optional[sqlite3.Connection] = None) -> bool:
    """Elimina un contacto por id. Devuelve True si eliminó."""
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    cur = conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    conn.commit()
    affected = cur.rowcount
    if close:
        conn.close()
    return affected > 0

def print_contact_row(c: Dict) -> None:
    print(f"[{c['id']}] {c['name']} — Tel: {c['phone'] or '-'} — Email: {c['email'] or '-'}")

def main_menu() -> None:
    """Bucle principal del menú. Mantiene una conexión abierta para eficiencia."""
    with get_connection() as conn:
        create_table(conn)
        while True:
            print("\n--- AGENDA DE CONTACTOS ---")
            print("1) Añadir contacto")
            print("2) Listar contactos")
            print("3) Buscar contacto")
            print("4) Editar contacto")
            print("5) Eliminar contacto")
            print("0) Salir")
            choice = input("Elige una opción: ").strip()

            if choice == "1":
                name = input("Nombre: ").strip()
                phone = input("Teléfono: ").strip()
                email = input("Email: ").strip()
                if not name:
                    print("El nombre es obligatorio.")
                    continue
                contact_id = add_contact(name, phone, email, conn)
                print(f"Contacto añadido con id {contact_id}.")

            elif choice == "2":
                contacts = list_contacts(conn)
                if not contacts:
                    print("No hay contactos.")
                else:
                    for c in contacts:
                        print_contact_row(c)

            elif choice == "3":
                q = input("Buscar (nombre/teléfono/email): ").strip()
                results = search_contacts(q, conn)
                if not results:
                    print("No se encontraron coincidencias.")
                else:
                    for r in results:
                        print_contact_row(r)

            elif choice == "4":
                try:
                    cid = int(input("Id del contacto a editar: ").strip())
                except ValueError:
                    print("Id inválido.")
                    continue
                contact = get_contact(cid, conn)
                if not contact:
                    print("Contacto no encontrado.")
                    continue
                print("Deja vacío para mantener el valor actual.")
                new_name = input(f"Nombre [{contact['name']}]: ").strip() or contact['name']
                new_phone = input(f"Teléfono [{contact['phone'] or '-'}]: ").strip() or (contact['phone'] or "")
                new_email = input(f"Email [{contact['email'] or '-'}]: ").strip() or (contact['email'] or "")
                ok = update_contact(cid, new_name, new_phone, new_email, conn)
                print("Contacto actualizado." if ok else "No se pudo actualizar.")

            elif choice == "5":
                try:
                    cid = int(input("Id del contacto a eliminar: ").strip())
                except ValueError:
                    print("Id inválido.")
                    continue
                contact = get_contact(cid, conn)
                if not contact:
                    print("Contacto no encontrado.")
                    continue
                confirm = input(f"¿Eliminar {contact['name']}? (s/N): ").strip().lower()
                if confirm == "s":
                    deleted = delete_contact(cid, conn)
                    print("Eliminado." if deleted else "No se eliminó.")
                else:
                    print("Cancelado.")

            elif choice == "0":
                print("¡Adiós!")
                break
            else:
                print("Opción no válida. Intenta de nuevo.")

if __name__ == "__main__":
    main_menu()
 
