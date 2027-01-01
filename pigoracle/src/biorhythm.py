"""Traditional illustrative 23/28/33-day cycles; not health measurements."""
from datetime import date,timedelta
from math import sin,pi
CYCLES=(("Physique",23),("Émotionnel",28),("Intellectuel",33))
def values(birth,target):
    age=(target-birth).days
    if age<0:raise ValueError("La date de consultation précède la naissance.")
    return {name:100*sin(2*pi*age/period) for name,period in CYCLES}
def series(birth,target,days=15):
    first=max(birth,target-timedelta(days=days))
    return [(first+timedelta(days=i),values(birth,first+timedelta(days=i))) for i in range((target+timedelta(days=days)-first).days+1)]
def summary(birth,target):
    return "Biorythmes symboliques — "+target.strftime("%d/%m/%Y")+"\n"+ "\n".join(f"{n} ({p} jours) : {values(birth,target)[n]:+.0f} %" for n,p in CYCLES)+"\n\nCourbes traditionnelles calculées par sinusoïdes à partir de la date de naissance. Ces valeurs ne mesurent ni la santé, ni les émotions, ni les capacités réelles et ne permettent pas de prédire un événement."
