"""Render one panel per recovery direction from the archived logs. Requires matplotlib."""
from pathlib import Path
import os
import csv
import gzip
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.cache' / 'mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, ScalarFormatter
from matplotlib.lines import Line2D

def read(f):
    op = gzip.open if f.suffix == '.gz' else open
    with op(f, 'rt', encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))

def group(rows):
    data = defaultdict(lambda:defaultdict(list))
    for r in rows:
        data[r['unit']][r['seed']].append(r)
    assert len(data)==12 and all(len(v)==6 for v in data.values())
    return data

def limits(seq):
    lo, hi=min(seq),max(seq)
    pad=max((hi-lo)*.1,1.e-6)
    return lo-pad,hi+pad

def draw(arm, logs, folds, shared=None):
    ft=shared is not None
    ink, teal, rust = '#15374b', '#006c6d', '#a43e0c'
    fig, grid = plt.subplots(8 if ft else 4,3,figsize=(13.5,16.6 if ft else 11.8))
    fig.subplots_adjust(left=.085, right=.978, top=.916 if ft else .886, bottom=.064 if ft else .074,
                        wspace=.28 if ft else .16,hspace=.67 if ft else .46)
    fig.text(.06,.963 if ft else .952,arm+'   /   '+('Fine-tuning' if ft else 'Training')+' and validation',
             fontsize=21,weight='bold',color=ink)
    fig.text(.06,.939 if ft else .919,'GSE90063    /    Zero-shot    /    12 directions    /    6 seeds per panel',fontsize=12,color=ink)
    markers=[Line2D([0],[0],color=teal,lw=2,label='Train MSE'),
             Line2D([0],[0],color=rust,lw=2,ls='--',label='Validation MSE'),
             Line2D([0],[0],color=rust,marker='o',ms=5,lw=0,label='Selected')]
    fig.legend(handles=markers,loc='upper right',ncol=3,bbox_to_anchor=(.99,.978 if ft else .972),frameon=False,
               fontsize=11,labelcolor=ink,columnspacing=1.45)
    for i,f in enumerate(folds):
        u=f['unit']
        axes=(grid[(i//3)*2,i%3],grid[(i//3)*2+1,i%3]) if ft else (grid[i//3,i%3],)*2
        axes[0].set_title('P'+f['panel']+'   /   '+f['target']+'      ·      '+f['atoms'],loc='left',fontsize=10.8,
                          pad=7,color=ink,weight='bold')
        for j,(ax,col) in enumerate(zip(axes,['train','val'])):
            if j==0 or ft:
                ax.set_axisbelow(True)
                ax.grid(axis='y',color='#d7e1e6',lw=.7)
                ax.spines[['top','right']].set_visible(False)
                for side in ['left','bottom']:ax.spines[side].set_color('#a9bac4')
                ax.tick_params(labelsize=9,colors='#385362',length=3)
                ax.yaxis.set_major_locator(MaxNLocator(3 if ft else 5))
                ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
                ax.xaxis.set_major_locator(MaxNLocator(5,integer=True))
                if ft:
                    ax.set_ylim(*shared[u,col])
                    ax.set_xlim(-1,41)
                else:
                    ax.set_ylim(.52,1.53)
                    ax.set_xlim(-2,longest+2)
                if i%3==0:ax.set_ylabel(('Train' if j==0 else 'Validation')+' MSE' if ft else 'MSE',
                                        color=ink,fontsize=10)
            for seed,rs in logs[u].items():
                x=[int(v['step' if ft else 'epoch']) for v in rs]
                y=[float(v[col]) for v in rs]
                ax.plot(x,y,color=rust if j else teal,lw=1.,alpha=.7,ls='--' if j else '-')
                if j:
                    k=next(k for k,v in enumerate(rs) if int(v['chosen']))
                    ax.scatter(x[k],y[k],s=14,color=rust,edgecolor='white',linewidth=.35,zorder=4)
    foot=('Update step   /   Step 0 is the shared starting checkpoint. Compare the same panel and row across runs.' if ft else
          'Epoch   /   Each line ends at the last recorded epoch. Dots mark the minimum validation MSE for each run.')
    fig.text(.5,.022,foot,ha='center',color=ink,fontsize=11)
    fig.savefig(ROOT/'curves'/(arm+'.png'),dpi=150,facecolor='white',
                metadata={'Description':'Unsmoothened MSE by direction and seed. Source: '+('byloss/data/curves.csv' if ft else 'curves/'+arm+'.csv.gz')})
    plt.close(fig)

if __name__=='__main__':
    folds=read(ROOT/'byloss/data/folds.csv')
    longest=max(int(t['epochs']) for t in read(ROOT/'byloss/earlier/runs.csv'))
    ftrows=read(ROOT/'byloss/data/curves.csv')
    shared={(f['unit'],col):limits([float(v[col])for v in ftrows if v['unit']==f['unit']])
            for f in folds for col in ('train','val')}
    for name in sorted({r['arm'] for r in ftrows}):
        draw(name,group([r for r in ftrows if r['arm']==name]),folds,shared)
    for f in sorted((ROOT/'curves').glob('*.csv.gz')):
        draw(f.name.split('.')[0],group(read(f)),folds)
    print('Rendered',len(list((ROOT/'curves').glob('*.png'))),'plots.')
