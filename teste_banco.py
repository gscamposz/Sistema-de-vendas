import tempfile, unittest
from pathlib import Path
from datetime import date
from banco import Banco,cents
class Test(unittest.TestCase):
    def test_fluxo(self):
        with tempfile.TemporaryDirectory() as tmp:
            b=Banco(Path(tmp)/'test.db')
            c=b.salvar('INSERT INTO clientes(nome,telefone) VALUES(?,?)',('Ana','123'))
            p=b.salvar('INSERT INTO produtos(nome,preco) VALUES(?,?)',('Café',1500))
            items=[(p,'Café',2,1500)]
            with self.assertRaises(ValueError):b.venda(None,items,0,'Pix')
            v=b.venda(c,items,1000,'Pix')
            b.pagar(v,500,'Dinheiro')
            with self.assertRaises(ValueError):b.pagar(v,1501,'Pix')
            self.assertEqual(b.rows('SELECT saldo FROM resumo')[0][0],1500)
            b.pagar(v,1500,'Pix')
            b.venda(None,items,3000,'Dinheiro')
            v2=b.venda(c,items,0,'Pix');b.cancelar(v2)
            d=date.today().isoformat()
            a,r,s=b.dashboard(d,d)
            self.assertEqual((a['total'],r['recebido'],s['saldo'],a['n']),(6000,6000,0,2))
            b.salvar('UPDATE produtos SET preco=3000 WHERE id=?',(p,))
            self.assertEqual(b.rows('SELECT preco FROM itens WHERE venda=?',(v,))[0][0],1500)
            b.backup(Path(tmp)/'backup.db')
            backup=Banco(Path(tmp)/'backup.db')
            self.assertEqual(len(backup.rows('SELECT * FROM vendas')),3)
            backup.conn.close();b.conn.close()
    def test_money(self):
        self.assertEqual(cents('12,34'),1234)
        for s in ['-1','NaN','Infinity','1.001','a']:
            with self.assertRaises(ValueError):cents(s)
if __name__=='__main__':unittest.main()
