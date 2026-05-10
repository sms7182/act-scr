

import uuid
import requests
import json
from datetime import datetime,timezone
import psycopg2
import time
import sys
import asyncio
import aiohttp

connection=psycopg2.connect(database="analyst",user="postgres",password="postgres",host="localhost",port=5432)
cursor=connection.cursor()
now=datetime.now()
ns=now.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

def categoryStaticData():
    subCategories=[]
    subCategories.append("hair-products")
    subCategories.append("face")
    subCategories.append("eye-and-eyebrow")
    subCategories.append("eyebrow-cosmetics")
    subCategories.append("lip")
    subCategories.append("nail-care")
    return subCategories
async def categoryData():
    caturl="https://api.digikala.com/v1/categories/personal-appliance/?_rch=db340a7f7c4f"
    async with aiohttp.ClientSession() as session:
        async with session.get(caturl) as r:
             ctData=await r.json()
             cat=ctData['data']
             subCategories=ctData['data']['sub_categories']
             sqlFetch="select count(*) from digikala_sub_categories"
             cursor.execute(sqlFetch)
             result = cursor.fetchone()
             count_value = result[0]
             if len(subCategories)>count_value:
                for sc in subCategories:
                    "https://api.digikala.com/v1/categories/personal-care/search/?_rch=db340a7f7c4f&page=1"
                    sql="insert into  digikala_sub_categories(data,datetime,category_type) select %s,%s,%s  where not exists(select * from digikala_sub_categories where category_type=%s)"
                    datatoinsert=json.dumps(sc)
                    cursor.execute(sql,(datatoinsert,ns,sc['code'],sc['code']))
                    cursor.connection.commit()
        return subCategories

def dump_json(pdetail:any,key:str):
    seo=pdetail["data"][key]
    return json.dumps(seo)

async def fetchProducts():
   # sortNums=[27,29]
    sortNums=[1,22,4,7,20,21,25,27,29,26]
    
    # subCategories=await categoryData()
    subCategories=categoryStaticData()
    for s in sortNums:
        for sbc in subCategories:
            try:
             productsUrl=f"https://api.digikala.com/v1/categories/{sbc}/search/?_rch=db340a7f7c4f&page=1&sort={s}"
            # productspercat=requests.get(productsUrl)
             async with aiohttp.ClientSession() as session:
                async with session.get(productsUrl) as r:
                  productspercat= await r.json()
                  print(productspercat)
                  await asyncio.sleep(10)
                  await fetch(productspercat,s)
            except:
               continue

async def fetch(prData,sort):
            for pr in prData['data']['products']:
                try:
                    async with  aiohttp.ClientSession() as session:
                        url='https://api.digikala.com/v2/product/'+str(pr['id'])+'/?_rch=db340a7f7c4f'
                        async with session.get(url) as r:
                            pdetail=await r.json()
                            sql="insert into  products(data) values(%s)"
                            datatoinsert=json.dumps(pdetail)
                            is_inactive = pdetail.get('data', {}).get('product', {}).get('is_inactive')
                            if is_inactive is not None and is_inactive==True:
                                continue
                            cursor.execute(sql,(datatoinsert,))
                            cursor.connection.commit()
                            dseo=dump_json(pdetail=pdetail,key="seo")                
                            dproduct=dump_json(pdetail,"product")
                            productid=pdetail['data']['product']['id']
                            dbigdata=dump_json(pdetail,"bigdata_tracker_data")
                            ddatalayer=dump_json(pdetail,"data_layer")
                            dservice=dump_json(pdetail,"dk_service")
                            ddynamic_pdp_carousel=dump_json(pdetail,"dynamic_pdp_carousel")
                            ddynamic_touch_points=dump_json(pdetail,"dynamic_touch_points")
                            dintrack=dump_json(pdetail,"intrack")
                            dlanding=dump_json(pdetail,"landing_touchpoint")
                            dpromotion=dump_json(pdetail,"promotion_banner")
                            detailq="INSERT INTO public.ext_digi_products(seo, product, bigdata_tracker_data, data_layer, dk_service, dynamic_pdp_carousel, dynamic_touch_points, intrack, landing_touchpoint, promotion_banner, datatime, sort, internal_product_id) VALUES ( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                            cursor.execute(detailq,(dseo,dproduct,dbigdata,ddatalayer,dservice,ddynamic_pdp_carousel,ddynamic_touch_points,dintrack,dlanding,dpromotion,ns,sort,productid))
                            cursor.connection.commit()
                            await asyncio.sleep(10)
                except:
                    continue   
async def fetchBasalam():
    keywords=[{"query":"beauty-lip","ba":"لوازم-آرایش-مراقبت-لب"},{"query":"beauty-lip","ba":"لوازم-آرایش-مراقبت-لب"},{"query":"beauty-face","ba":"لوازم-آرایش-چشم"},{"query":"beauty-brush-tools","ba":"لوازم-آرایش-ابرو"},{"query":"skin-moraghebat","ba":"بهداشت-مراقبت-بدن"},{"query":"perfum","ba":"عطر-ادکلن"},{"query":"beauty-tools","ba":"لوازم-آرایش-ابرو"},{"query":"skin-shampoo","ba":"شامپو بدن"},{"query":"shampoo","ba":"شامپو"},{"query":"sun","ba":"ضد-آفتاب"}]
    sorts=["pricedesc","price","rank","newest"]
    for s in sorts:
        for search in keywords:
            q=search.get("ba")
            queryindb=search.get("query")
            url=f"https://services.basalam.com/web/v1/search/product/search?from=0&q={q}&size=12&sort{s}"
            try:
                async with aiohttp.ClientSession() as session:
                     async with session.get(url) as r:
                        fd= await r.json()
                        for i in range(len((fd["products"]))):
                            product= fd["products"][i]
                            productId=product["id"]
                            productSql="INSERT INTO public.baProducts(product,productId,queryFa,queryEn,sort,datetime) values(%s,%s,%s,%s,%s,%s)"
                            productdata=json.dumps(product)
                            cursor.execute(productSql,(productdata,productId,q,queryindb,s,ns))
                            cursor.connection.commit()
                await asyncio.sleep(20)
            except:
                continue


async def main():
    digiTask= asyncio.create_task(fetchProducts())
    # baTask=asyncio.create_task(fetchBasalam())
    await asyncio.gather(digiTask)

if __name__=="__main__":
     asyncio.run(main())