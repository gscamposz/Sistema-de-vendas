# -*- coding: utf-8 -*-
import os, sys, csv, sqlite3
from pathlib import Path
from datetime import date, datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox as mb, simpledialog as sd, filedialog as fd
from banco import Banco, cents, money

BASE=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'SistemaVendas'
BASE.mkdir(parents=True,exist_ok=True)
DB=BASE/'vendas.sqlite3'
FORMS=['Dinheiro','Pix','Cartão de débito','Cartão de crédito','Outro']
BG='#f1f5f9'; NAV='#14283f'; ACC='#087f75'; FG='#172b40'

class App:
    def __init__(self,root):
        self.root=root; self.db=Banco(DB); self.cart=[]
        root.title('Venda Fácil | Controle de vendas e fiados'); root.geometry('1050x680'); root.minsize(780,540); root.configure(bg=BG)
        style=ttk.Style(); style.theme_use('clam'); style.configure('TButton',padding=7,font=('Segoe UI',10)); style.configure('Treeview',rowheight=30,font=('Segoe UI',10)); style.configure('Treeview.Heading',font=('Segoe UI',10,'bold')); style.configure('TCombobox',padding=5); style.configure('TEntry',padding=5)
        side=tk.Frame(root,bg=NAV,width=176); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='VENDA FÁCIL',bg=NAV,fg='white',font=('Segoe UI',16,'bold')).pack(pady=(25,5))
        tk.Label(side,text='Controle local',bg=NAV,fg='#a7bbc9').pack(pady=(0,22))
        self.content=tk.Frame(root,bg=BG); self.content.pack(side='left',fill='both',expand=True,padx=20,pady=16)
        for name,fn in [('Dashboard',self.dashboard),('Nova venda',self.sale),('Histórico de vendas',self.history),('Produtos',self.products),('Clientes',self.clients),('Contas a receber',self.debts),('Configurações',self.settings)]:
            tk.Button(side,text=name,command=lambda f=fn:self.safe(f),bg=NAV,fg='white',activebackground=ACC,activeforeground='white',bd=0,anchor='w',padx=16,pady=12,font=('Segoe UI',10)).pack(fill='x')
        tk.Label(side,text='Offline • v1.0',bg=NAV,fg='#a7bbc9').pack(side='bottom',pady=15)
        self.daily(); self.dashboard(); root.protocol('WM_DELETE_WINDOW', self.close)
    def close(self):
        try:
            self.db.backup(BASE/'backups'/(date.today().isoformat()+'.sqlite3'))
            self.db.conn.close()
            self.root.destroy()
        except Exception as e: mb.showerror('Erro ao fechar',str(e),parent=self.root)
    def safe(self,fn):
        try: return fn()
        except Exception as e: mb.showerror('Não foi possível concluir',str(e),parent=self.root)
    def page(self,title,sub=''):
        for w in self.content.winfo_children(): w.destroy()
        tk.Label(self.content,text=title,bg=BG,fg=FG,font=('Segoe UI',23,'bold')).pack(anchor='w')
        tk.Label(self.content,text=sub,bg=BG,fg='#52677a',font=('Segoe UI',10)).pack(anchor='w',pady=(0,12))
    def bar(self):
        f=tk.Frame(self.content,bg=BG); f.pack(fill='x',pady=5); return f
    def btn(self,p,text,fn): return ttk.Button(p,text=text,command=lambda:self.safe(fn))
    def label(self,p,text): return tk.Label(p,text=text,bg=BG,fg=FG,font=('Segoe UI',10))
    def tree(self,cols,parent=None):
        p=parent or self.content; f=tk.Frame(p,bg=BG); f.pack(fill='both',expand=True,pady=8)
        t=ttk.Treeview(f,columns=[str(i) for i in range(len(cols))],show='headings',selectmode='browse')
        for i,(name,w) in enumerate(cols): t.heading(str(i),text=name); t.column(str(i),width=w,minwidth=55,stretch=True)
        scroll=ttk.Scrollbar(f,orient='vertical',command=t.yview); t.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); t.pack(fill='both',expand=True)
        return t
    def selected(self,t):
        if not t.selection(): raise ValueError('Selecione um registro na lista.')
        return int(t.item(t.selection()[0],'values')[0])
    def dialog(self,title,fields):
        win=tk.Toplevel(self.root); win.title(title); win.transient(self.root); win.grab_set(); win.resizable(False,False); win.configure(bg=BG)
        result=[]; entries=[]
        for i,(label,value,choices) in enumerate(fields):
            self.label(win,label).grid(row=i,column=0,padx=12,pady=8,sticky='w')
            var=tk.StringVar(value=value)
            e=ttk.Combobox(win,textvariable=var,values=choices,state='readonly',width=30) if choices else ttk.Entry(win,textvariable=var,width=33)
            e.grid(row=i,column=1,padx=12,pady=8); entries.append(var)
        def ok(): result.extend(v.get().strip() for v in entries); win.destroy()
        ttk.Button(win,text='Confirmar',command=ok).grid(row=len(fields),column=1,padx=12,pady=12,sticky='e')
        win.bind('<Return>',lambda e:ok()); win.bind('<Escape>',lambda e:win.destroy()); win.wait_window(); return result or None
    def dashboard(self):
        self.page('Dashboard','Informações reais, sem projeções. Recebimentos pela data do pagamento.')
        f=self.bar(); today=date.today(); start=tk.StringVar(value=today.replace(day=1).isoformat()); end=tk.StringVar(value=today.isoformat())
        self.label(f,'De').pack(side='left'); ttk.Entry(f,textvariable=start,width=12).pack(side='left',padx=4); self.label(f,'Até').pack(side='left'); ttk.Entry(f,textvariable=end,width=12).pack(side='left',padx=4)
        cards=tk.Frame(self.content,bg=BG); cards.pack(fill='x',pady=8)
        t=self.tree([('Dia',120),('Vendas',90),('Valor vendido',150)])
        def refresh():
            a0=date.fromisoformat(start.get()); b0=date.fromisoformat(end.get())
            if a0>b0: raise ValueError('Período inválido.')
            a,b,c=self.db.dashboard(a0.isoformat(),b0.isoformat())
            for w in cards.winfo_children(): w.destroy()
            for i,(title,val) in enumerate([('Total vendido',money(a['total'])),('Recebido no período',money(b['recebido'])),('Dívidas em aberto (geral)',money(c['saldo'])),('Vendas no período',str(a['n'])),('Clientes devedores (geral)',str(c['clientes']))]):
                box=tk.Frame(cards,bg='white',padx=10,pady=12); box.grid(row=i//3,column=i%3,sticky='nsew',padx=4,pady=4); cards.columnconfigure(i%3,weight=1)
                tk.Label(box,text=title,bg='white',fg='#52677a',font=('Segoe UI',9)).pack(anchor='w'); tk.Label(box,text=val,bg='white',fg=ACC,font=('Segoe UI',18,'bold')).pack(anchor='w')
            t.delete(*t.get_children())
            for r in self.db.rows('SELECT substr(data,1,10) dia,COUNT(*) n,SUM(total) total FROM vendas WHERE cancelada=0 AND substr(data,1,10) BETWEEN ? AND ? GROUP BY dia ORDER BY dia DESC',(start.get(),end.get())): t.insert('','end',values=(r['dia'],r['n'],money(r['total'])))
        self.btn(f,'Filtrar',refresh).pack(side='left',padx=5); refresh()
    def products(self):
        self.page('Produtos','Cadastro e preços. Alterações não modificam vendas anteriores.')
        f=self.bar(); search=tk.StringVar(); ttk.Entry(f,textvariable=search,width=25).pack(side='right')
        t=self.tree([('ID',55),('Produto',280),('Preço',120),('Situação',100)])
        def refresh(*_):
            t.delete(*t.get_children())
            for r in self.db.rows('SELECT * FROM produtos WHERE nome LIKE ? ORDER BY nome',('%'+search.get()+'%',)): t.insert('','end',values=(r['id'],r['nome'],money(r['preco']),'Ativo' if r['ativo'] else 'Inativo'))
        def edit(existing=False):
            r=self.db.rows('SELECT * FROM produtos WHERE id=?',(self.selected(t),))[0] if existing else None
            v=self.dialog('Produto',[('Nome',r['nome'] if r else '',None),('Preço (R$)',str(r['preco']/100) if r else '',None),('Situação','Ativo' if not r or r['ativo'] else 'Inativo',['Ativo','Inativo'])])
            if not v:return
            n,p,s=v; p=cents(p)
            if not n or p<=0: raise ValueError('Nome e preço positivo são obrigatórios.')
            args=(n,p,int(s=='Ativo'))
            self.db.salvar('UPDATE produtos SET nome=?,preco=?,ativo=? WHERE id=?',args+(r['id'],)) if r else self.db.salvar('INSERT INTO produtos(nome,preco,ativo) VALUES(?,?,?)',args); refresh()
        self.btn(f,'Cadastrar',edit).pack(side='left'); self.btn(f,'Editar',lambda:edit(True)).pack(side='left',padx=6); search.trace_add('write',refresh); refresh()
    def clients(self):
        self.page('Clientes','Nome, telefone e saldo individual.')
        f=self.bar(); search=tk.StringVar(); ttk.Entry(f,textvariable=search,width=25).pack(side='right')
        t=self.tree([('ID',50),('Nome',220),('Telefone',135),('Dívida',130)])
        def refresh(*_):
            t.delete(*t.get_children())
            for r in self.db.rows('SELECT c.*,COALESCE((SELECT SUM(saldo) FROM resumo WHERE cliente=c.id AND cancelada=0),0) saldo FROM clientes c WHERE nome LIKE ? OR telefone LIKE ? ORDER BY nome',('%'+search.get()+'%',)*2): t.insert('','end',values=(r['id'],r['nome'],r['telefone'],money(r['saldo'])))
        def edit(existing=False):
            r=self.db.rows('SELECT * FROM clientes WHERE id=?',(self.selected(t),))[0] if existing else None
            v=self.dialog('Cliente',[('Nome',r['nome'] if r else '',None),('Telefone',r['telefone'] if r else '',None)])
            if not v:return
            if not v[0]:raise ValueError('Informe o nome.')
            self.db.salvar('UPDATE clientes SET nome=?,telefone=? WHERE id=?',tuple(v)+(r['id'],)) if r else self.db.salvar('INSERT INTO clientes(nome,telefone) VALUES(?,?)',v); refresh()
        self.btn(f,'Cadastrar',edit).pack(side='left'); self.btn(f,'Editar',lambda:edit(True)).pack(side='left',padx=5); self.btn(f,'Histórico',lambda:self.history(self.selected(t))).pack(side='left'); search.trace_add('write',refresh); refresh()
    def sale(self):
        self.cart=[]
        self.page('Nova venda','Adicione os produtos e informe a condição de pagamento.')
        clients={'Consumidor não identificado':None}; clients.update({str(r['id'])+' - '+r['nome']:r['id'] for r in self.db.rows('SELECT * FROM clientes ORDER BY nome')})
        products={str(r['id'])+' - '+r['nome']+' | '+money(r['preco']):r for r in self.db.rows('SELECT * FROM produtos WHERE ativo=1 ORDER BY nome')}
        f=self.bar(); self.label(f,'Cliente').pack(side='left'); cv=tk.StringVar(value=next(iter(clients))); ttk.Combobox(f,textvariable=cv,values=list(clients),state='readonly',width=35).pack(side='left',padx=5)
        f=self.bar(); pv=tk.StringVar(); ttk.Combobox(f,textvariable=pv,values=list(products),state='readonly',width=36).pack(side='left'); q=tk.StringVar(value='1'); ttk.Entry(f,textvariable=q,width=5).pack(side='left',padx=5)
        t=self.tree([('Produto',230),('Qtd.',70),('Unitário',105),('Subtotal',120)])
        total=tk.StringVar(); payment=tk.StringVar(value='Pago integralmente'); amount=tk.StringVar(value='0'); form=tk.StringVar(value=FORMS[0])
        def refresh():
            t.delete(*t.get_children())
            for i,(_,n,u,p) in enumerate(self.cart): t.insert('','end',iid=str(i),values=(n,u,money(p),money(u*p)))
            total.set(money(sum(u*p for _,_,u,p in self.cart)))
        def add():
            if pv.get() not in products:raise ValueError('Selecione um produto.')
            u=int(q.get())
            if not 0<u<=100000:raise ValueError('Quantidade inválida.')
            r=products[pv.get()]; self.cart.append((r['id'],r['nome'],u,r['preco'])); refresh()
        def remove():
            if not t.selection():raise ValueError('Selecione um item.')
            self.cart.pop(int(t.selection()[0])); refresh()
        self.btn(f,'Adicionar',add).pack(side='left'); self.btn(f,'Remover item',remove).pack(side='left',padx=5)
        f=self.bar(); self.label(f,'Pagamento').pack(side='left'); ttk.Combobox(f,textvariable=payment,values=['Pago integralmente','Fiado','Parcial'],state='readonly',width=19).pack(side='left',padx=4); self.label(f,'Pago (parcial)').pack(side='left'); ttk.Entry(f,textvariable=amount,width=9).pack(side='left',padx=4)
        f=self.bar(); self.label(f,'Forma').pack(side='left'); ttk.Combobox(f,textvariable=form,values=FORMS,state='readonly',width=18).pack(side='left',padx=5); tk.Label(f,textvariable=total,bg=BG,fg=ACC,font=('Segoe UI',22,'bold')).pack(side='right')
        def save():
            value=sum(u*p for _,_,u,p in self.cart); paid=value if payment.get()=='Pago integralmente' else 0 if payment.get()=='Fiado' else cents(amount.get())
            if payment.get()=='Parcial' and not 0<paid<value:raise ValueError('Pagamento parcial precisa ser maior que zero e menor que o total.')
            vid=self.db.venda(clients[cv.get()],self.cart,paid,form.get()); self.cart=[]; mb.showinfo('Venda registrada','Venda nº '+str(vid)); self.sale()
        self.btn(self.content,'Registrar venda',save).pack(anchor='e'); refresh()
    def history(self,client=None):
        self.page('Histórico de vendas','Consulte itens, pagamentos e situação de cada venda.')
        f=self.bar(); t=self.tree([('ID',50),('Data',145),('Cliente',145),('Total',95),('Pago',95),('Saldo',95),('Situação',90)])
        def refresh():
            t.delete(*t.get_children())
            sql='SELECT r.*,COALESCE(c.nome,"Sem cadastro") nome FROM resumo r LEFT JOIN clientes c ON c.id=r.cliente'
            for r in self.db.rows(sql+(' WHERE r.cliente=?' if client else '')+' ORDER BY r.id DESC',(client,) if client else ()):
                status='Cancelada' if r['cancelada'] else 'Quitada' if not r['saldo'] else 'Parcial' if r['recebido'] else 'Fiado'
                t.insert('','end',values=(r['id'],r['data'],r['nome'],money(r['total']),money(r['recebido']),money(r['saldo']),status))
        def cancel():
            vid=self.selected(t)
            if mb.askyesno('Cancelar','Cancelar esta venda sem pagamento?'):self.db.cancelar(vid);refresh()
        self.btn(f,'Detalhes',lambda:self.details(self.selected(t))).pack(side='left'); self.btn(f,'Cancelar venda',cancel).pack(side='left',padx=5); self.btn(f,'Exportar CSV',lambda:self.export(t)).pack(side='left'); refresh()
    def details(self,vid):
        r=self.db.rows('SELECT * FROM resumo WHERE id=?',(vid,))[0]
        lines=['Venda nº '+str(vid),'Data: '+r['data'],'Total: '+money(r['total']),'Recebido: '+money(r['recebido']),'Saldo: '+money(r['saldo']),'','PRODUTOS']
        for i in self.db.rows('SELECT * FROM itens WHERE venda=?',(vid,)): lines.append('{} x {} — {}'.format(i['qtd'],i['nome'],money(i['qtd']*i['preco'])))
        lines+=['','PAGAMENTOS']
        for p in self.db.rows('SELECT * FROM pagamentos WHERE venda=? ORDER BY id',(vid,)):lines.append(p['data']+' | '+p['forma']+' | '+money(p['valor']))
        mb.showinfo('Detalhes da venda','\n'.join(lines),parent=self.root)
    def debts(self):
        self.page('Contas a receber','Selecione uma compra pendente para receber ou quitar.')
        f=self.bar(); t=self.tree([('Venda',65),('Cliente',180),('Data',140),('Total',95),('Pago',95),('Dívida',95)])
        def refresh():
            t.delete(*t.get_children())
            for r in self.db.rows('SELECT r.*,c.nome FROM resumo r JOIN clientes c ON c.id=r.cliente WHERE r.cancelada=0 AND saldo>0 ORDER BY c.nome,r.id'):t.insert('','end',values=(r['id'],r['nome'],r['data'],money(r['total']),money(r['recebido']),money(r['saldo'])))
        def pay(full=False):
            vid=self.selected(t); saldo=self.db.rows('SELECT saldo FROM resumo WHERE id=?',(vid,))[0]['saldo']
            v=self.dialog('Registrar recebimento',[('Valor (R$)',str(saldo/100),None),('Forma',FORMS[0],FORMS)])
            if not v:return
            value=cents(v[0])
            if full and value!=saldo:raise ValueError('Para quitar, informe o saldo integral.')
            self.db.pagar(vid,value,v[1]); refresh()
        self.btn(f,'Receber pagamento',pay).pack(side='left'); self.btn(f,'Quitar',lambda:pay(True)).pack(side='left',padx=5); self.btn(f,'Detalhes',lambda:self.details(self.selected(t))).pack(side='left'); self.btn(f,'Exportar CSV',lambda:self.export(t)).pack(side='left',padx=5); refresh()
    def export(self,t):
        p=fd.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not p:return
        with open(p,'w',encoding='utf-8-sig',newline='') as file:
            w=csv.writer(file,delimiter=';');w.writerow([t.heading(c,'text') for c in t['columns']])
            for i in t.get_children():
                w.writerow([("'"+str(x)) if str(x).startswith(('=','+','-','@','\t','\r')) else x for x in t.item(i,'values')])
        mb.showinfo('Exportação','Arquivo salvo.')
    def daily(self):
        folder=BASE/'backups';folder.mkdir(exist_ok=True); p=folder/(date.today().isoformat()+'.sqlite3')
        self.db.backup(p)
        self.root.after(3600000,lambda:self.safe(self.daily))
    def settings(self):
        self.page('Configurações','Dados locais e cópias de segurança.')
        self.label(self.content,'Banco de dados: '+str(DB)).pack(anchor='w')
        def backup():
            p=fd.asksaveasfilename(defaultextension='.sqlite3',filetypes=[('SQLite','*.sqlite3')])
            if p:
                if Path(p).resolve()==DB.resolve():raise ValueError('Escolha outro arquivo.')
                self.db.backup(p);mb.showinfo('Backup','Cópia salva.')
        def restore():
            p=fd.askopenfilename(filetypes=[('SQLite','*.sqlite3')])
            if not p:return
            if Path(p).resolve()==DB.resolve():raise ValueError('Selecione uma cópia de segurança.')
            source=sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
            try:
                if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Backup inválido.')
                for table in ['clientes','produtos','vendas','itens','pagamentos','resumo']:source.execute('SELECT * FROM '+table+' LIMIT 0')
                if not mb.askyesno('Restaurar','Substituir os dados atuais? Uma cópia anterior será criada.'):return
                self.db.backup(BASE/('antes_restaurar_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.sqlite3'))
                source.backup(self.db.conn);self.cart=[];mb.showinfo('Restauração','Dados restaurados.');self.dashboard()
            finally:source.close()
        self.btn(self.content,'Criar backup manual',backup).pack(anchor='w',pady=8)
        self.btn(self.content,'Restaurar backup',restore).pack(anchor='w',pady=8)
        if os.name=='nt':
            startup=Path(os.environ['APPDATA'])/'Microsoft'/'Windows'/'Start Menu'/'Programs'/'Startup'/'VendaFacil.lnk'
            def disable():
                if startup.exists():startup.unlink()
                mb.showinfo('Inicialização','Abertura automática desativada. Para reativar, execute INSTALAR.bat novamente.')
            self.btn(self.content,'Desativar abertura automática',disable).pack(anchor='w',pady=8)
        self.label(self.content,'Backup diário automático na pasta backups. Copie também para um pendrive.').pack(anchor='w',pady=8)

if __name__=='__main__':
    if os.name=='nt':
        import ctypes
        ctypes.windll.kernel32.CreateMutexW.restype=ctypes.c_void_p
        mutex=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\VendaFacilUnicaInstancia')
        if ctypes.windll.kernel32.GetLastError()==183:sys.exit(0)
    root=tk.Tk(); App(root); root.mainloop()
