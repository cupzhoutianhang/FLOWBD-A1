"""Manuscript Figures 4, 6 and 7 from the revised manuscript."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

def render(data_dir, output_dir, dpi=300):
    D=Path(data_dir);ROOT=Path(output_dir)
    ROOT.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'axes.edgecolor':'#9ba6b0','grid.color':'#e3e7eb','grid.linewidth':.5,'pdf.fonttype':42,'svg.fonttype':'none'})
    navy='#566b9b'; teal='#4e8791'; red='#c76c69'; gold='#d6a263'; purple='#9580aa'
    def panel(ax,s):ax.text(-.16,1.07,s,transform=ax.transAxes,weight='bold',fontsize=10,color='#222')
    def save(fig,n):
        n={3:4,5:6,6:7}[n]
        fig.savefig(ROOT/f'fig{n}.png',dpi=dpi,facecolor='white')
        fig.savefig(ROOT/f'fig{n}.pdf',facecolor='white')
        plt.close(fig)
    b=pd.read_csv(D/'paired_outputs_v4.csv')
    ev=(b.agent_voltage_V-b.reference_voltage_V)/b.reference_voltage_V*100
    ep=(b.agent_pressure_kPa-b.reference_pressure_kPa)/b.reference_pressure_kPa*100
    fig,axs=plt.subplots(2,2,figsize=(7.15,4.45));fig.subplots_adjust(left=.10,right=.98,bottom=.11,top=.94,wspace=.39,hspace=.57)
    ax=axs[0,0];ax.scatter(b.reference_voltage_V,b.agent_voltage_V,c=b.case_id,cmap='cividis',s=17,alpha=.85)
    lims=[b.reference_voltage_V.min(),b.reference_voltage_V.max()];ax.plot(lims,lims,'--',color='#888',lw=.8);ax.set(xlabel='Reference voltage (V)',ylabel='Agent voltage (V)');panel(ax,'a')
    ax=axs[0,1];mu=ep.mean();sd=ep.std();ax.scatter((b.reference_pressure_kPa+b.agent_pressure_kPa)/2,ep,color=gold,s=17,alpha=.8)
    ax.axhline(mu,color=navy,lw=1);ax.axhline(mu+1.96*sd,color=red,ls='--',lw=1);ax.axhline(mu-1.96*sd,color=red,ls='--',lw=1)
    ax.set(xlabel='Mean pressure drop (kPa)',ylabel='Relative difference (%)');panel(ax,'b')
    ax=axs[1,0];parts=ax.violinplot([ev,ep],showmedians=True,showextrema=False)
    for pc,c in zip(parts['bodies'],[teal,purple]):pc.set_facecolor(c);pc.set_alpha(.3);pc.set_edgecolor(c)
    rng=np.random.default_rng(42);ax.scatter(np.repeat([1,2],len(b))+rng.normal(0,.03,len(b)*2),np.r_[ev,ep],color='#555',s=5,alpha=.4);ax.axhline(0,c='#999',lw=.6);ax.set(xticks=[1,2],xticklabels=['Voltage','Pressure drop'],ylabel='Relative difference (%)');panel(ax,'c')
    ax=axs[1,1]
    for e,c,label in [(ev,navy,'Voltage (n = 72)'),(ep,red,'Pressure drop (n = 72)')]:
        x=np.sort(abs(e));ax.step(np.r_[0,x],np.r_[0,np.arange(1,len(x)+1)/len(x)],where='post',color=c,lw=1.4,label=label)
    ax.set(xlabel='Absolute relative difference (%)',ylabel='Empirical cumulative fraction',xlim=(0,2.6),ylim=(0,1.03));ax.legend(loc='lower right',frameon=False,fontsize=7);ax.grid();panel(ax,'d');save(fig,3)

    t=pd.read_csv(D/'time_assumptions_v4.csv');colors=[navy,red,teal];N=96
    fig=plt.figure(figsize=(7.15,4.65));gs=fig.add_gridspec(2,2,height_ratios=[1.35,1],left=.10,right=.94,bottom=.12,top=.94,wspace=.4,hspace=.63)
    ax=fig.add_subplot(gs[0,:]);nn=np.arange(1,201)
    for (_,r),col in zip(t.iterrows(),colors):ax.plot(nn,r.preparation_min+nn*(r.active_min_per_case+r.review_min_per_case),label=r.method,color=col,lw=1.5)
    xx=390/21;yy=30+29*xx;ax.plot(xx,yy,'o',color=red,ms=3.5);ax.axvline(xx,color=red,ls=':',lw=.9)
    ax.annotate('GUI–Agent break-even: 18.57\nAgent lower from 19 tasks',xy=(xx,yy),xytext=(64,2400),fontsize=7,color='#333',arrowprops={'arrowstyle':'->','color':'#666','lw':.7})
    ax.set(xlabel='Number of submitted tasks',ylabel='Cumulative human time (min)',xlim=(0,200),ylim=(0,6100));ax.grid();ax.legend(frameon=False,ncol=3,loc='upper left',fontsize=7);panel(ax,'a')
    ax=fig.add_subplot(gs[1,0]);prep=t.preparation_min.to_numpy();active=N*t.active_min_per_case.to_numpy();review=N*t.review_min_per_case.to_numpy()
    ax.bar(t.method,prep,color='#dce0e8',label='Preparation');ax.bar(t.method,active,bottom=prep,color=navy,label='Active');ax.bar(t.method,review,bottom=prep+active,color='#edcfa3',label='Review');ax.set(ylabel='Human time at 96 tasks (min)',ylim=(0,3500));ax.legend(frameon=False,ncol=3,fontsize=6.1,loc='upper center');panel(ax,'b')
    ax=fig.add_subplot(gs[1,1]);preps=np.arange(240,661,60);am=np.arange(3,10);M=np.array([[(p-30)/(29-(a+3)) for a in am]for p in preps]);im=ax.imshow(M,origin='lower',aspect='auto',cmap=LinearSegmentedColormap.from_list('cost',['#d4e4e7','#f0d4b3','#ca7770']))
    ax.set(xticks=range(len(am)),xticklabels=am,yticks=range(len(preps)),yticklabels=preps,xlabel='Agent active time (min/task)',ylabel='Agent preparation (min)');fig.colorbar(im,ax=ax,label='Break-even task count',fraction=.045,pad=.025);panel(ax,'c');save(fig,5)

    d=pd.read_csv(D/'battery_response_v4.csv').sort_values(['depth_mm','flow_mL_min']);depths=np.sort(d.depth_mm.unique());flows=np.sort(d.flow_mL_min.unique());H,Q=np.meshgrid(depths,flows,indexing='ij')
    fig,axs=plt.subplots(2,2,figsize=(7.15,4.75));fig.subplots_adjust(left=.10,right=.90,bottom=.16,top=.94,wspace=.43,hspace=.55)
    cool=LinearSegmentedColormap.from_list('cool',['#edf4f5','#c2d8df','#95a5cc','#51678d']);warm=LinearSegmentedColormap.from_list('warm',['#fff4de','#f1d1ad','#e7a299','#a45359'])
    ax=axs[0,0];z=d.voltage_V.to_numpy().reshape(len(depths),len(flows));cf=ax.contourf(Q,H,z,levels=12,cmap=cool);fig.colorbar(cf,ax=ax,label='Voltage (V)',fraction=.045,pad=.025);ax.set(xlabel='Flow rate (mL/min)',ylabel='Channel depth (mm)');panel(ax,'a')
    ax=axs[0,1];z=d.pressure_kPa.to_numpy().reshape(len(depths),len(flows));cf=ax.contourf(Q,H,z,levels=12,cmap=warm);fig.colorbar(cf,ax=ax,label='Pressure drop (kPa)',fraction=.045,pad=.025);ax.set(xlabel='Flow rate (mL/min)',ylabel='Channel depth (mm)');panel(ax,'b')
    ax=axs[1,0];sc=ax.scatter(d.pressure_kPa,d.voltage_V,c=d.depth_mm,s=10+80*(d.flow_mL_min-10)/30,cmap=cool,alpha=.6,edgecolors='none');fig.colorbar(sc,ax=ax,label='Depth (mm)',fraction=.045,pad=.025)
    handles=[ax.scatter([],[],s=10+80*(q-10)/30,color='#8c99aa',alpha=.7,edgecolors='none')for q in [10,25,40]]
    ax.legend(handles,['10','25','40'],title='Flow rate (mL/min)',loc='upper center',bbox_to_anchor=(.5,-.31),ncol=3,frameon=False,fontsize=6.5,title_fontsize=6.5,handletextpad=.4,columnspacing=.9,borderpad=0)
    ax.set(xlabel='Pressure drop (kPa)',ylabel='Voltage (V)');panel(ax,'c')
    ax=axs[1,1]
    for idx,col in zip([0,4,7,10,14],[red,gold,teal,navy,purple]):
        h=depths[idx];q=d[np.isclose(d.depth_mm,h)];label=f'{h:.3f}'.rstrip('0').rstrip('.')+' mm';ax.plot(q.flow_mL_min,q.illustrative_score,color=col,lw=1.5,label=label)
    ax.set(xlabel='Flow rate (mL/min)',ylabel='Composite index');ax.grid(alpha=.7);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.31),ncol=3,frameon=False,fontsize=6.5,handlelength=1.5,columnspacing=.9,borderpad=0);panel(ax,'d');save(fig,6)
