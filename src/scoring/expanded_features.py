"""Versioned retrospective candidates. No discount fields, net/tax/paid totals,
customer identifiers or employee demographics enter candidate predictors.
Uses the baseline extraction unchanged for target and eligibility.
"""
import math
from datetime import datetime
from collections import Counter
from scoring.features import extract
VERSION='expanded-retrospective-v1'
BASE_NUM=['log_gross','log_lines','TrafficCount','category_count','dominant_category_share']
BASE_CAT=['LocationId','channel_name','open_hour','day_of_week','payment_bits','dominant_category']
NUMERIC=BASE_NUM+['gross_per_line','unit_count','gross_per_unit','quantity_missing','category_concentration','subcategory_count','unique_items','modifier_share','seat_count','order_span_minutes','duration_minutes','duration_invalid','weekend','hour_sin','hour_cos','table_present','loyalty_present','payment_count','payment_mixed','card_share','cash_share','other_share','gift_payment_present','nonpos_payment_present','cashdebit_present','pettycash_present','payment_amount_missing','tip_observed','tip_zero','log_tip','tip_gross_ratio','void_present','void_count','void_amount','void_gross_ratio','void_units','void_unit_ratio','void_amount_missing','void_reason_count','item_channel_count','item_pos_source_count','payment_pos_source_count','item_employee_count','payment_employee_count']
CATEGORICAL=BASE_CAT+['dominant_subcategory','dominant_void_reason']

def num(x):
 try:
  y=float(x);return y if math.isfinite(y) else None
 except (TypeError,ValueError):return None

def parsed(x):
 try:return datetime.fromisoformat(x.replace('Z','+00:00'))
 except (AttributeError,ValueError,TypeError):return None

def derive(ticket,channel_name):
 out=extract(ticket,channel_name)
 if not out['eligible']:return out
 items=ticket['ItemsSold'] or [];payments=ticket['Payments'] or [];voids=ticket['Voids'] or [];gross=out['gross']
 def vals(rows,key):return [num(r.get(key)) for r in rows]
 def complete_sum(rows,key):
  v=vals(rows,key);return sum(v) if all(x is not None for x in v) else None
 def distinct(rows,key):return len({str(r[key]) for r in rows if r.get(key) is not None})
 quantities=vals(items,'Quantity');units=sum(quantities) if all(v is not None and v>=0 for v in quantities) else None
 category=Counter();sub=Counter()
 for item in items:
  value=num(item.get('GrossPrice'))
  if value is not None:
   category[str(item.get('ItemMajorCatName') or 'UNKNOWN')]+=value;sub[str(item.get('ItemSubCatName') or 'UNKNOWN')]+=value
 opened,closed=parsed(ticket.get('OpenTime')),parsed(ticket.get('CloseTime'));duration=None
 if opened and closed:
  try:duration=(closed-opened).total_seconds()/60
  except TypeError:pass
 valid_duration=duration is not None and 0<=duration<=1440
 orders=[parsed(i.get('OrderTime')) for i in items];orders=[v for v in orders if v]
 span=None
 try:
  if orders:span=(max(orders)-min(orders)).total_seconds()/60
 except TypeError:pass
 amounts=vals(payments,'Amount');valid_payment=bool(amounts) and all(v is not None and v>=0 for v in amounts) and sum(amounts)>0
 def share(kind):
  if not valid_payment:return None
  total=0
  for p,v in zip(payments,amounts):
   k='cash' if str(p.get('PayCatName','')).upper()=='CASH' else 'card' if p.get('IsCreditCard') is True else 'other'
   if k==kind:total+=v
  return total/sum(amounts)
 tips=vals(payments,'Gratuity');tip_ok=bool(tips) and all(v is not None and v<=0 for v in tips);tip=-sum(tips) if tip_ok else None
 va=complete_sum(voids,'Amount');vu=complete_sum(voids,'Quantity');reasons=Counter(str(v.get('VoidCategoryName') or 'UNKNOWN') for v in voids)
 hour=opened.hour+opened.minute/60 if opened else None
 out.update(gross_per_line=gross/len(items),unit_count=units,gross_per_unit=gross/units if units and units>0 else None,quantity_missing=sum(v is None for v in quantities),category_concentration=sum((v/gross)**2 for v in category.values()),subcategory_count=len(sub),dominant_subcategory=max(sub,key=lambda k:(sub[k],k)) if sub else 'UNKNOWN',unique_items=distinct(items,'ItemId'),modifier_share=sum(i.get('ParentSequence') not in (None,0,'0') for i in items)/len(items),seat_count=distinct(items,'Seat'),order_span_minutes=span if span is not None and 0<=span<=1440 else None,duration_minutes=duration if valid_duration else None,duration_invalid=int(not valid_duration),weekend=int(out['day_of_week'] in ('1','7')),hour_sin=math.sin(2*math.pi*hour/24) if hour is not None else None,hour_cos=math.cos(2*math.pi*hour/24) if hour is not None else None,table_present=int(bool(ticket.get('TableName'))),loyalty_present=int(ticket.get('LoyaltyId') not in (None,'',0,'0')),payment_count=len(payments),payment_mixed=int(out['payment_bits'].count('1')>1),card_share=share('card'),cash_share=share('cash'),other_share=share('other'),gift_payment_present=int(any(p.get('IsGiftCard') or p.get('IsGiftCert') for p in payments)),nonpos_payment_present=int(any(p.get('IsNonPOS') for p in payments)),cashdebit_present=int(any(p.get('IsCashDebit') for p in payments)),pettycash_present=int(any(p.get('IsPettyCash') for p in payments)),payment_amount_missing=sum(v is None for v in amounts),tip_observed=int(tip_ok),tip_zero=int(tip==0) if tip_ok else None,log_tip=math.log1p(tip) if tip_ok else None,tip_gross_ratio=tip/gross if tip_ok else None,void_present=int(bool(voids)),void_count=len(voids),void_amount=va,void_gross_ratio=va/gross if va is not None else None,void_units=vu,void_unit_ratio=vu/units if vu is not None and units and units>0 else None,void_amount_missing=sum(v is None for v in vals(voids,'Amount')),void_reason_count=len(reasons),dominant_void_reason=max(reasons,key=lambda k:(reasons[k],k)) if reasons else 'NONE',item_channel_count=distinct(items,'RevenueCenterId'),item_pos_source_count=distinct(items,'PosSourceId'),payment_pos_source_count=distinct(payments,'PosSourceId'),item_employee_count=distinct(items,'EmployeeId'),payment_employee_count=distinct(payments,'EmployeeId'))
 return out
