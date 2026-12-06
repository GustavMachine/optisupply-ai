"""Deterministic rolling-origin sales forecasting; no future features."""
import argparse
import json
import math
import sqlite3
from pathlib import Path
from statistics import mean
from .ingest import select_series

MODELS = ('seasonal_naive', 'moving_average', 'ses', 'croston', 'sba')


def predict(history, horizon, model, alpha=0.1):
    if not history or horizon < 1 or not 0 < alpha <= 1 or any(not math.isfinite(v) or v < 0 for v in history):
        raise ValueError('Invalid forecast inputs')
    if model not in MODELS:
        raise ValueError('Unknown model')
    if model == 'seasonal_naive':
        tail = history[-7:]
        return [float(tail[i % len(tail)]) for i in range(horizon)]
    if model == 'moving_average':
        level = mean(history[-28:])
    elif model == 'ses':
        level = history[0]
        for v in history[1:]:
            level += alpha * (v - level)
    else:
        events = [(i+1, v) for i, v in enumerate(history) if v > 0]
        if not events:
            return [0.0] * horizon
        last, size = events[0]
        interval = float(last)
        for day, v in events[1:]:
            size += alpha * (v-size)
            interval += alpha * (day-last-interval)
            last = day
        level = size/interval * (1-alpha/2 if model == 'sba' else 1)
    return [float(level)] * horizon


def metrics(actual, forecast):
    if not actual or len(actual) != len(forecast):
        raise ValueError('Aligned nonempty inputs required')
    errors = [p-a for a,p in zip(actual,forecast)]
    absolute = sum(map(abs,errors))
    total = sum(actual)
    return {'mae': absolute/len(errors), 'rmse': math.sqrt(mean(e*e for e in errors)),
            'wape': absolute/total if total else None, 'bias': mean(errors)}


def empirical_radius(errors, coverage=0.9):
    if not errors or not 0 < coverage < 1:
        raise ValueError('Calibration errors and valid coverage required')
    ordered = sorted(map(abs, errors))
    return ordered[min(len(ordered)-1, math.ceil(coverage*len(ordered))-1)]


def evaluate(history, horizon=28, selection_folds=3, calibration_folds=4):
    if horizon < 1 or selection_folds < 1 or calibration_folds < 1:
        raise ValueError('Positive fold counts and horizon required')
    cutoff = len(history)-horizon*(selection_folds+calibration_folds+1)
    if cutoff < 28:
        raise ValueError('Insufficient history')
    scores = {}
    for model in MODELS:
        actual, fitted = [], []
        for k in range(selection_folds):
            end = cutoff+k*horizon
            actual.extend(history[end:end+horizon])
            fitted.extend(predict(history[:end],horizon,model))
        scores[model] = metrics(actual,fitted)
    winner = min(MODELS,key=lambda m:scores[m]['mae'])
    errors = []
    for k in range(calibration_folds):
        end = cutoff+(selection_folds+k)*horizon
        errors.extend(a-p for a,p in zip(history[end:end+horizon],predict(history[:end],horizon,winner)))
    radius = empirical_radius(errors)
    train = history[:-horizon]
    actual = history[-horizon:]
    forecast = predict(train,horizon,winner)
    lower = [max(0,p-radius) for p in forecast]
    upper = [p+radius for p in forecast]
    return {'model':winner,'selection_metrics':scores,'test_metrics':metrics(actual,forecast),
            'test_benchmarks':{m:metrics(actual,predict(train,horizon,m)) for m in MODELS},
            'test_actual':actual,'test_forecast':forecast,'lower':lower,'upper':upper,
            'interval_nominal_coverage':0.9,'test_coverage':mean(l<=a<=u for l,a,u in zip(lower,actual,upper)),
            'calibration_radius':radius,'future_forecast':predict(history,horizon,winner),
            'first_selection_cutoff':cutoff,'test_cutoff':len(train)}


def run(database, horizon=28, limit=30):
    with sqlite3.connect(database) as con:
        last = con.execute('SELECT max(day) FROM sales').fetchone()[0]
        if last is None or last < 28+8*horizon:
            raise ValueError('Insufficient database history')
        # Select series before any model-selection window to avoid selection leakage.
        selected = select_series(con,last-8*horizon,limit)
        results = []
        for sid, profile, _, _ in selected:
            rows = con.execute('SELECT day,units FROM sales WHERE id=? ORDER BY day',(sid,)).fetchall()
            if [r[0] for r in rows] != list(range(1,last+1)):
                raise ValueError(f'Nonconsecutive history: {sid}')
            results.append({'id':sid,'profile':profile,**evaluate([r[1] for r in rows],horizon)})
    return {'target':'observed sales, not uncensored demand','last_observed_day':last,'horizon':horizon,'results':results}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--horizon',type=int,default=28)
    parser.add_argument('--limit',type=int,default=30)
    args=parser.parse_args()
    if not args.database.is_file():
        parser.error('Database does not exist')
    args.output.write_text(json.dumps(run(args.database,args.horizon,args.limit),indent=2,allow_nan=False)+'\n')

if __name__ == '__main__':
    main()
