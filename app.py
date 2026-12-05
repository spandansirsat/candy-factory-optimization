from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
st.set_page_config(page_title='Nassau | Factory optimization',layout='wide')
@st.cache_data
def load(name):
    return pd.read_csv(Path(__file__).parent/'data'/f'{name}.csv')
a=load('aggregated'); rec=load('final_recommendations'); factories=load('factory_coordinates').Factory.tolist(); rates=load('simulation_assumptions').set_index('Metric').Value
q=np.array([rates['P10 Cost Rate'],rates['P50 Cost Rate'],rates['P90 Cost Rate']]); assumptions=load('shipping_assumptions').set_index('Ship Mode'); mid=assumptions.mean(axis=1)
st.title('Nassau Candy | Factory optimization')
st.caption('Decision support • geographical efficiency • conditional financial scenarios')
st.warning('Illustrative assumptions, not verified delivery or dispatch improvements. Factory capacity and implementation costs are unknown. Business data requires publication approval.')
with st.sidebar:
    st.header('Scenario controls')
    products=st.multiselect('Products',sorted(a['Product Name'].unique()),default=sorted(a['Product Name'].unique()))
    regions=st.multiselect('Regions',sorted(a.Region.unique()),default=sorted(a.Region.unique()))
    modes=st.multiselect('Ship modes',sorted(a['Ship Mode'].unique()),default=sorted(a['Ship Mode'].unique()))
    speed=st.slider('Distance efficiency priority (vs profit)',0,100,50)/100
    st.caption('Distance is a speed proxy, not measured lead time.')
b=a[a['Product Name'].isin(products)&a.Region.isin(regions)&a['Ship Mode'].isin(modes)]
if b.empty: st.info('Select at least one product, region and shipping mode with records.'); st.stop()
def metrics(g,label):
    n=g.Records.sum(); cur=g['Current distance'].sum(); alt=g[label+' distance'].sum(); delta=cur-alt; vals=np.sort(delta*q); bounds=sorted([delta*.001,delta*.005]); imp=g[label+' improved'].sum(); worse=g[label+' worsened'].sum()
    return {'Records':n,'Current km':cur/n,'Candidate km':alt/n,'Reduction %':100*delta/cur if cur else 0,'Worst $':bounds[0],'P10 $':vals[0],'P50 $':vals[1],'P90 $':vals[2],'Best $':bounds[1],'Improved %':100*imp/n,'Worsened %':100*worse/n,'Unchanged %':100*(n-imp-worse)/n,'Conditional loss %':100 if delta< -1e-6 else 0,'Assumed dispatch days':(g['Ship Mode'].map(mid)*g.Records).sum()/n}
def show(g,label):
    m=metrics(g,label); c=st.columns(4); c[0].metric('Records',f"{m['Records']:,.0f}"); c[1].metric('Average distance',f"{m['Candidate km']:,.2f} km",f"{m['Reduction %']:.2f}% reduction",delta_color='off'); c[2].metric('Median savings',f"${m['P50 $']:,.2f}"); c[3].metric('Assumed dispatch',f"{m['Assumed dispatch days']:.2f} days",'0 days change',delta_color='off'); st.dataframe(pd.DataFrame([m]).round(2),hide_index=True,use_container_width=True)
    if m['P10 $']<0: st.error('Financial warning: negative conservative savings under the assumed rates.')
    if m['Worsened %']>0: st.warning(f"{m['Worsened %']:.2f}% of selected records have longer geographical distances.")
    return m
ov,sim,what,rank,risk,model=st.tabs(['Overview','Factory simulator','What-if','Recommendations','Risk & impact','Models & limitations'])
with ov:
    st.subheader('Filtered product-level plan'); m=show(b,'Recommended'); st.bar_chart(pd.Series({'Current':m['Current km'],'Product plan':m['Candidate km'],'Nearest per record':metrics(b,'Nearest')['Candidate km']},name='Average km')); st.subheader('Full dataset KPIs (fixed)'); st.dataframe(load('final_kpi_summary'),hide_index=True,use_container_width=True)
with sim:
    st.subheader('Compare all five factories'); product=st.selectbox('Product',sorted(b['Product Name'].unique())); g=b[b['Product Name']==product]; rows=[]
    for f in factories:
        r=metrics(g,f); r['Factory']=f; rows.append(r)
    t=pd.DataFrame(rows); t['Current assignment']=t.Factory.eq(g.Factory.iloc[0]); t['Interactive score']=speed*t['Reduction %'].clip(lower=0)/max(t['Reduction %'].max(),1e-9)*100+(1-speed)*t['P10 $'].clip(lower=0)/max(t['P10 $'].max(),1e-9)*100; t.loc[t['P10 $']<0,'Interactive score']=-t.loc[t['P10 $']<0,'Worsened %']; t=t.sort_values('Interactive score',ascending=False); st.dataframe(t.round(2),hide_index=True,use_container_width=True); st.bar_chart(t.set_index('Factory')[['P10 $','P50 $','P90 $']]); st.caption('All factory options have identical assumed dispatch time; distance and financial scores share the same underlying distance proxy.')
    st.subheader('Full-history risk-adjusted factory rankings'); st.dataframe(load('ranked_factory_scenarios').query('`Product Name` == @product')[['Candidate Factory','Risk Adjusted Rank','Scenario Risk Score','Scenario Confidence Score','Factory Option Score','Scenario Recommendation']].round(2),hide_index=True,use_container_width=True)
with what:
    st.subheader('Test an alternative assignment'); label=st.selectbox('Assignment',['Recommended','Nearest','Current']+factories); show(b,label); st.caption('Nearest is an unconstrained record-level benchmark, not a fixed product assignment.')
with rank:
    st.subheader('Product recommendations'); r=rec[rec['Product Name'].isin(products)].copy(); rows=[]
    for _,x in r.iterrows():
        g=b[b['Product Name']==x['Product Name']];
        if len(g):
            m=metrics(g,'Recommended'); rows.append({'Product Name':x['Product Name'],'Best Factory':x['Best Factory'],'Reduction %':m['Reduction %'],'P10 $':m['P10 $'],'P50 $':m['P50 $'],'P90 $':m['P90 $'],'Worsened %':m['Worsened %'],'Full-history risk':x['Revised Risk Level'],'Full-history confidence':x['Scenario Confidence Score'],'Full-history action':x['Recommended Action'],'Full-history rank':x['Final Rank']})
    t=pd.DataFrame(rows); t['Interactive score']=speed*t['Reduction %'].clip(lower=0)/max(t['Reduction %'].max(),1e-9)*100+(1-speed)*t['P10 $'].clip(lower=0)/max(t['P10 $'].max(),1e-9)*100; t.loc[t['P10 $']<0,'Interactive score']=-t.loc[t['P10 $']<0,'Worsened %']; st.dataframe(t.sort_values('Interactive score',ascending=False).round(2),hide_index=True,use_container_width=True); st.caption('Slider ranks filtered fixed product assignments by distance versus conservative dollars. Full-history risk and confidence remain fixed.'); st.subheader('Full-history top three options'); st.dataframe(load('final_top_n_options').loc[lambda x:x['Product Name'].isin(products),['Product Name','Candidate Factory','Risk Adjusted Rank','P10 Savings ($)','Scenario Recommendation']].round(2),hide_index=True,use_container_width=True)
with risk:
    st.subheader('Filtered financial uncertainty'); m=metrics(b,'Recommended'); st.bar_chart(pd.Series({k:m[k] for k in ['Worst $','P10 $','P50 $','P90 $','Best $']})); cost=st.number_input('Illustrative implementation expense ($)',min_value=0.,value=0.,step=100.); st.metric('Conservative savings after expense',f"${m['P10 $']-cost:,.2f}"); st.write(f"Longer-distance exposure: {m['Worsened %']:.2f}%"); st.write(f"Conditional loss frequency before implementation expenses: {m['Conditional loss %']:.0f}%"); st.warning('Loss frequency is mechanical under a shared positive rate; it is not a real-world probability. All five priority products target Secret Factory: validate capacity and concentration risk.'); st.subheader('Full-history scenario bounds'); st.dataframe(load('scenario_risk_summary').round(2),hide_index=True,use_container_width=True)
with model:
    st.subheader('Dispatch model evaluation (simulated target)'); st.dataframe(load('full_model_comparison').round(4),hide_index=True,use_container_width=True); st.write('The shipping-mode baseline slightly outperforms the three ML models. The dashboard uses assumed mode midpoints, not a validated factory-specific predictor. Actual lead-time reduction is not estimable.'); st.dataframe(load('shipping_assumptions'),hide_index=True); st.write('Rates: triangular $0.001 / $0.003 / $0.005 per record-km; 10,000 draws, shared across records. Percentiles are conditional scenario outcomes, not confidence intervals.'); st.subheader('Exploratory clusters'); st.dataframe(load('route_cluster_summary').round(2),hide_index=True); st.dataframe(load('product_cluster_summary').round(2),hide_index=True); st.caption('Risk/confidence weights and thresholds are heuristic; no observed alternate factory assignments or actual freight costs. Straight-line postal centroid distances are not road distances.')
