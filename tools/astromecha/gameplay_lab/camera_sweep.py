#!/usr/bin/env python3
"""Bounded analytical tether comparison; not browser or comfort qualification.

Uses SciPy matrix exponentials independently of the GDScript closed form.
The prescribed heavy-craft profile uses 4 m/s² main acceleration and 1 m/s²
reverse acceleration. Actual actuator ramps and assistance belong to the
recorded browser campaign, not this analytical reference.
"""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from scipy.linalg import expm
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PROFILES = {
    'main_coast_brake': [(2.0,(0,0,-4)),(4.0,(0,0,0)),(8.0,(0,0,1)),(6.0,(0,0,0))],
    'lateral_vertical': [(2.0,(0.4,0.4,0)),(4.0,(0,0,0)),(2.0,(-0.4,-0.4,0)),(6.0,(0,0,0))],
    'short_impulses': [(0.3,(0,0,-4)),(0.3,(0,0,0))]*4+[(6.0,(0,0,0))],
}


def transition(omega:float,zeta:float,dt:float):
    # Augment acceleration as a constant state: [displacement,relvelocity,a].
    return expm(np.array([[0,1,0],[-omega*omega,-2*zeta*omega,-1],[0,0,0]],float)*dt)


def simulate(profile,omega,zeta,model,rate=60,irregular=False):
    error=np.zeros(3); velocity=np.zeros(3); time=0.; world_velocity=np.zeros(3)
    trace=[]; index=0; cache={}
    for duration,accel in profile:
        remaining=duration
        acceleration=np.array(accel,float)
        if model=='radial': acceleration[:2]=0
        while remaining>1e-10:
            dt=min(remaining, [0.011,0.041,0.007,0.025,0.016,0.113][index%6] if irregular else 1/rate)
            key=round(dt,12)
            if key not in cache: cache[key]=transition(omega,zeta,dt)
            matrix=cache[key]
            if model=='rigid':
                error[:]=0;velocity[:]=0
            else:
                state=matrix@np.vstack((error,velocity,acceleration))
                error,velocity=state[0],state[1]
            world_velocity+=np.array(accel)*dt
            time+=dt;remaining-=dt;index+=1
            trace.append([time,*error,*velocity,*world_velocity])
    return np.array(trace)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    results=[]; selected={}
    for omega in (2.,3.5,6.):
        for zeta in (.7,1.,1.3):
            for model in ('rigid','radial','elastic_3d'):
                for name,profile in PROFILES.items():
                    trace=simulate(profile,omega,zeta,model)
                    peak=float(np.linalg.norm(trace[:,1:4],axis=1).max())
                    coast_start=2. if name=='main_coast_brake' else (2. if name=='lateral_vertical' else 2.4)
                    coast_end=6. if name in ('main_coast_brake','lateral_vertical') else 8.4
                    coast=trace[(trace[:,0]>=coast_start-1e-8)&(trace[:,0]<coast_end-1e-8)]
                    threshold=max(peak*.05,.01)
                    remainder=np.maximum.accumulate(np.linalg.norm(coast[:,1:4],axis=1)[::-1])[::-1]
                    settled=coast[remainder<=threshold]
                    settling=float(settled[0,0]-coast_start) if len(settled) else None
                    row={'profile':name,'model':model,'omega_rad_s':omega,'damping_ratio':zeta,
                         'peak_displacement_m':peak,'peak_relative_speed_m_s':float(np.linalg.norm(trace[:,4:7],axis=1).max()),
                         'coast_settling_s_5_percent_or_1cm':settling,'coast_rebound_m':float(max(0.,-coast[:,3].min())) if name=='main_coast_brake' else None,
                         'would_reach_3m_bound':peak>=3.,'rest_distance_m':24.,
                         'rate_comparison_final_state_max_error':0.}
                    truth=trace[-1,1:7]
                    for frequency in (30,120):
                        other=simulate(profile,omega,zeta,model,rate=frequency)
                        row['rate_comparison_final_state_max_error']=max(row['rate_comparison_final_state_max_error'],float(np.max(np.abs(other[-1,1:7]-truth))))
                    irregular=simulate(profile,omega,zeta,model,irregular=True)
                    row['rate_comparison_final_state_max_error']=max(row['rate_comparison_final_state_max_error'],float(np.max(np.abs(irregular[-1,1:7]-truth))))
                    results.append(row)
                    if model=='radial' and name=='main_coast_brake':selected[(omega,zeta)]=trace
    document={'schema':1,'kind':'analytical_prescribed_acceleration_sweep','not_browser_measurement':True,
              'implementation':'independent scipy.linalg.expm reference','profile_acceleration_units':'m/s²',
              'profiles':PROFILES,'parameter_grid':{'omega_rad_s':[2.,3.5,6.],'damping_ratio':[.7,1.,1.3]},
              'follow_models':['rigid','radial','elastic_3d'],
              'rate_checks_hz':[30,60,120,'irregular 7–113 ms, event-split'],
              'limitations':['Prescribed acceleration omits actual actuator ramps and damping assistance.',
                             'Results do not establish subjective camera comfort or owner acceptance.',
                             'No camera collision, bounds or viewport clipping is represented in this linear sweep.',
                             'Frame-rate invariance here covers exact constant-acceleration transitions; browser sampling differs.'],
              'world_damping_contrast':{'equation':'equilibrium offset = -2*zeta*world_velocity/omega - acceleration/omega²',
                                       'constant_speed_m_s':8.,'omega_rad_s':3.5,'damping_ratio':1.,'persistent_lag_m':16/3.5,
                                       'relative_damped_persistent_lag_m':0.,'implemented_in_evaluator':False},
              'initial_recommendation':{'owner_default':'rigid pending footage and owner preference',
                                        'elastic_comparison':'radial omega2 zeta1, maximum displacement3m',
                                        'conservative_alternative':'radial omega3.5 zeta1',
                                        'reason':'Radial preserves lateral framing; critical damping avoids rebound; omega2 gives readable 1m response at 4m/s².'},
              'rows':results}
    (args.output/'camera-analytical-sweep.json').write_text(json.dumps(document,indent=2)+'\n')
    with (args.output/'camera-analytical-sweep.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)
    fig,axes=plt.subplots(3,1,figsize=(12,10),sharex=True)
    for (omega,zeta),trace in selected.items():
        label=f'ω={omega:g}, ζ={zeta:g}'
        style='-' if zeta==1 else ('--' if zeta<1 else ':')
        axes[0].plot(trace[:,0],trace[:,3],label=label,ls=style)
        if zeta==1:
            axes[1].plot(trace[:,0],trace[:,6],label=label)
    trace=selected[(2.,1.)]
    axes[2].plot(trace[:,0],-trace[:,9],color='#172D4C',label='Prescribed craft forward speed')
    for ax in axes:
        ax.axvspan(0,2,alpha=.08,color='green');ax.axvspan(6,14,alpha=.06,color='red');ax.grid(alpha=.2);ax.legend(ncol=3)
    axes[0].set_ylabel('Axial extension (m)');axes[1].set_ylabel('Relative velocity (m/s)');axes[2].set_ylabel('Forward speed (m/s)');axes[2].set_xlabel('Time (s)')
    axes[0].set_title('Analytical reference: 2 s main burn, 4 s coast, 8 s braking, 6 s settle\nActual physical gameplay and comfort remain separate measurements')
    fig.tight_layout();fig.savefig(args.output/'camera-analytical-sweep.png',dpi=150);plt.close(fig)
    print(json.dumps({'rows':len(results),'output':str(args.output),'max_final_rate_error':max(r['rate_comparison_final_state_max_error'] for r in results)}))

if __name__=='__main__':main()
