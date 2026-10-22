"""Manuscript Figures 3 and 5, ported from the author plotting script."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

def render(data_dir, output_dir, dpi=300):
    D=Path(data_dir);F=Path(output_dir)
    F.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(42)
    methods=['GUI','Fixed script','Agent']
    types=['Full model','Geometry','Operating','Output change']
    reasons=['Solver','Configuration','Geometry','Export','Timeout','Unit/parameter']
    a=pd.read_csv(D/'task_outcomes_v4.csv')
    P={'navy':'#9EAAD1','blue':'#C8D4E9','teal':'#CDE2E8','gold':'#F5DBB6','orange':'#F5DBB6','red':'#F59790','purple':'#DACFE5','gray':'#8C93A1','light':'#ECEEF2','ink':'#252525'}
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.3,'axes.labelcolor':P['ink'],'xtick.color':P['ink'],'ytick.color':P['ink'],'axes.edgecolor':'#AAB4BC','axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7,'grid.color':'#DDE4E8','grid.linewidth':.55,'pdf.fonttype':42,'svg.fonttype':'none'})
    def panel(ax,label): ax.text(-.12,1.08,label,transform=ax.transAxes,weight='bold',fontsize=9.5,color=P['ink'])
    def save(n,fig):
     from matplotlib.colors import to_rgb
     from matplotlib.patches import Rectangle
     palette={v.upper() for v in P.values() if v not in [P['ink'],P['gray']]}
     def dark(c):
      try:
       rgb=np.array(to_rgb(c));return tuple(np.clip(rgb*.70,0,1))
      except (ValueError,TypeError):return c
     for ax in fig.axes:
      legend=ax.get_legend()
      for line in list(ax.lines)+(list(legend.get_lines()) if legend else []):
       c=line.get_color()
       if isinstance(c,str) and c.upper() in palette:
        line.set_color(dark(c));line.set_markerfacecolor(c);line.set_markeredgecolor(dark(c))
      for patch in ax.patches:
       if isinstance(patch,Rectangle) and patch is not ax.patch:
        patch.set_edgecolor(dark(patch.get_facecolor()));patch.set_linewidth(.75)
     fig.tight_layout(rect=(0,.055,1,1))
     for e in ('png','pdf','svg'):fig.savefig(F/f'fig{n}.{e}',dpi=dpi,bbox_inches='tight',facecolor='white')
     plt.close(fig)

    rates=a.groupby(['method','task_type','round']).valid.mean().reset_index();summary=rates.groupby(['method','task_type']).valid.agg(['mean','std']).reset_index()
    fig=plt.figure(figsize=(7.15,4.35));gs=fig.add_gridspec(2,2,height_ratios=[1.55,1],width_ratios=[1.5,1],hspace=.42,wspace=.28)
    ax=fig.add_subplot(gs[0,:]);x=np.arange(4);offs=[-.22,0,.22];cols=[P['navy'],P['red'],P['teal']]
    for j,m in enumerate(methods):
     q=summary[summary.method==m];ax.errorbar(x+offs[j],q['mean']*100,yerr=q['std']*100,fmt='o',ms=6,capsize=3,lw=1.25,color=cols[j],label=m,zorder=3)
     for ti,t in enumerate(types):
      yy=rates[(rates.method==m)&(rates.task_type==t)].valid*100
      ax.scatter(np.full(len(yy),x[ti]+offs[j])+rng.normal(0,.022,len(yy)),yy,s=9,color=cols[j],alpha=.27,edgecolors='none')
    ax.set(xticks=x,xticklabels=types,ylabel='Valid completion (%)',ylim=(35,105));ax.grid(axis='y');ax.legend(ncol=3,frameon=False,loc='lower center');panel(ax,'a')
    ax=fig.add_subplot(gs[1,0]);fail=a[a.valid==0].groupby(['method','task_type']).size().unstack(fill_value=0).reindex(methods);left=np.zeros(3)
    for t,c in zip(types,[P['blue'],P['orange'],P['purple'],P['gray']]):ax.barh(methods,fail[t],left=left,label=t,color=c,height=.58);left+=fail[t].values
    ax.set(xlabel='Invalid tasks across 12 rounds');ax.grid(axis='x');ax.legend(ncol=2,frameon=False,fontsize=7);panel(ax,'b')
    ax=fig.add_subplot(gs[1,1]);mat=rates[rates.method=='Agent'].pivot(index='round',columns='task_type',values='valid')[types]
    im=ax.imshow(mat.values,aspect='auto',vmin=.5,vmax=1,cmap=LinearSegmentedColormap.from_list('rate',['#F59790','#F5DBB6','#CDE2E8','#6579AD']))
    ax.set(xticks=range(4),xticklabels=['Full','Geom.','Oper.','Output'],yticks=[0,5,11],yticklabels=[1,6,12],xlabel='Agent task category',ylabel='Round');fig.colorbar(im,ax=ax,label='Valid fraction',fraction=.05,pad=.03);panel(ax,'c');save(3,fig)
    c=pd.read_csv(D/'batch_rounds_v4.csv')
    fail_counts=pd.read_csv(D/'failure_categories.csv')['count'].to_numpy();fig=plt.figure(figsize=(7.15,4.25));gs=fig.add_gridspec(2,2,height_ratios=[1.2,1],wspace=.32,hspace=.5)
    ax=fig.add_subplot(gs[0,0]);q=c[c.submitted==96][['submitted','generated','configured','solved','valid']].mean();stages=['Submitted','Generated','Configured','Solved','Extracted'];ax.barh(stages[::-1],q.values[::-1],color=[P['teal'],P['blue'],P['navy'],P['purple'],P['gray']]);ax.set(xlabel='Mean cases in 96-case batches',xlim=(0,102));panel(ax,'a')
    ax=fig.add_subplot(gs[0,1]);g=c.groupby('submitted').valid.agg(['mean','std']);ax.errorbar(g.index,g['mean']/g.index*100,yerr=g['std']/g.index*100,fmt='o-',color=P['teal'],capsize=3);ax.set(xlabel='Submitted cases',ylabel='Valid completion (%)',ylim=(78,101));ax.grid();panel(ax,'b')
    ax=fig.add_subplot(gs[1,:]);order=np.arange(len(reasons));ax.bar(order,fail_counts,color=[P['orange'],P['purple'],P['red'],P['gold'],P['gray'],P['blue']]);cum=np.cumsum(fail_counts)/fail_counts.sum()*100;ax2=ax.twinx();ax2.plot(order,cum,'o-',color=P['navy']);ax2.axhline(80,color=P['gray'],ls='--');ax.set(xticks=order,xticklabels=reasons,ylabel='Failure category count');ax2.set(ylabel='Cumulative share (%)',ylim=(0,108));panel(ax,'c');save(5,fig)
