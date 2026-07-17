from app import create_app
app = create_app()

if __name__ == '__main__':
    from waitress import serve
    # O host 0.0.0.0 permite que o servidor aceite conexões de outros aparelhos na rede
    serve(app, host='0.0.0.0', port=8000, threads=6)