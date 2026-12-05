import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation
from contextlib import contextmanager

def cents(s):
    try:
        d=Decimal(str(s).strip().replace(',','.'))
        if not d.is_finite() or d<0 or d>10000000 or d!=d.quantize(Decimal('.01')):
            raise ValueError()
        return int(d*100)
    except (InvalidOperation, ValueError):
        raise ValueError('Informe um valor válido, com até duas casas decimais.')

def money(n): return 'R$ '+format(n/100,',.2f').replace(',','_').replace('.',',').replace('_','.')
def now(): return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

SCHEMA = """
CREATE TABLE IF NOT EXISTS clientes(id INTEGER PRIMARY KEY,nome TEXT NOT NULL,telefone TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS produtos(id INTEGER PRIMARY KEY,nome TEXT NOT NULL,preco INTEGER NOT NULL CHECK(preco>0),ativo INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS vendas(id INTEGER PRIMARY KEY,cliente INTEGER REFERENCES clientes(id),data TEXT NOT NULL,total INTEGER NOT NULL CHECK(total>0),cancelada INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS itens(id INTEGER PRIMARY KEY,venda INTEGER NOT NULL REFERENCES vendas(id),produto INTEGER REFERENCES produtos(id),nome TEXT NOT NULL,qtd INTEGER NOT NULL CHECK(qtd>0),preco INTEGER NOT NULL CHECK(preco>0));
CREATE TABLE IF NOT EXISTS pagamentos(id INTEGER PRIMARY KEY,venda INTEGER NOT NULL REFERENCES vendas(id),data TEXT NOT NULL,valor INTEGER NOT NULL CHECK(valor>0),forma TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS resumo AS SELECT v.*,COALESCE((SELECT SUM(valor) FROM pagamentos p WHERE p.venda=v.id),0) recebido, total-COALESCE((SELECT SUM(valor) FROM pagamentos p WHERE p.venda=v.id),0) saldo FROM vendas v;
"""
class Banco:
    def __init__(self,path):
        self.path=path
        self.conn=sqlite3.connect(str(path))
        self.conn.row_factory=sqlite3.Row
        self.conn.execute('PRAGMA foreign_keys=ON')
        self.conn.executescript(SCHEMA)
    def rows(self,sql,args=()): return self.conn.execute(sql,args).fetchall()
    def salvar(self,sql,args=()):
        with self.conn: return self.conn.execute(sql,args).lastrowid
    def venda(self,cliente,itens,pago,forma):
        if not itens: raise ValueError('Adicione pelo menos um produto.')
        total=sum(q*p for _,_,q,p in itens)
        if total<=0 or pago<0 or pago>total: raise ValueError('Pagamento inválido.')
        if pago<total and not cliente: raise ValueError('Selecione um cliente para venda fiada.')
        with self.conn:
            vid=self.conn.execute('INSERT INTO vendas(cliente,data,total) VALUES(?,?,?)',(cliente,now(),total)).lastrowid
            for pid,nome,q,p in itens:
                self.conn.execute('INSERT INTO itens(venda,produto,nome,qtd,preco) VALUES(?,?,?,?,?)',(vid,pid,nome,q,p))
            if pago: self.conn.execute('INSERT INTO pagamentos(venda,data,valor,forma) VALUES(?,?,?,?)',(vid,now(),pago,forma))
        return vid
    def pagar(self,vid,valor,forma):
        with self.conn:
            self.conn.execute('BEGIN IMMEDIATE')
            r=self.rows('SELECT saldo,cancelada FROM resumo WHERE id=?',(vid,))
            if not r or r[0]['cancelada'] or not 0<valor<=r[0]['saldo']: raise ValueError('Valor deve ser positivo e não superar a dívida.')
            self.conn.execute('INSERT INTO pagamentos(venda,data,valor,forma) VALUES(?,?,?,?)',(vid,now(),valor,forma))
    def cancelar(self,vid):
        with self.conn:
            r=self.rows('SELECT recebido,cancelada FROM resumo WHERE id=?',(vid,))
            if not r or r[0]['cancelada']: raise ValueError('Venda indisponível.')
            if r[0]['recebido']: raise ValueError('Venda com pagamento não pode ser cancelada sem controle de estorno.')
            self.conn.execute('UPDATE vendas SET cancelada=1 WHERE id=?',(vid,))
    def backup(self,path):
        target=sqlite3.connect(str(path))
        try: self.conn.backup(target)
        finally: target.close()
    def dashboard(self,inicio,fim):
        a=self.rows('SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM vendas WHERE cancelada=0 AND substr(data,1,10) BETWEEN ? AND ?',(inicio,fim))[0]
        b=self.rows('SELECT COALESCE(SUM(p.valor),0) recebido FROM pagamentos p JOIN vendas v ON v.id=p.venda WHERE v.cancelada=0 AND substr(p.data,1,10) BETWEEN ? AND ?',(inicio,fim))[0]
        c=self.rows('SELECT COALESCE(SUM(saldo),0) saldo,COUNT(DISTINCT CASE WHEN saldo>0 THEN cliente END) clientes FROM resumo WHERE cancelada=0')[0]
        return a,b,c
