from playwright.sync_api import sync_playwright
from curl_cffi import requests
from parsel import Selector
import json
import jmespath
from db import *
from config import *
from commanFunctions import *
from datetime import datetime


def extractdata(page,url):
	starttime = datetime.now()
	page.goto(url,wait_until="domcontentloaded",timeout=450000)
	# page.wait_for_timeout(1000)
	if not page.locator("//script[@id='__NEXT_DATA__']"):
		return
	
	json_data = json.loads(page.locator("//script[@id='__NEXT_DATA__']").first.text_content())
	productStartData = jmespath.search("props.pageProps.product",json_data) 
	productVariationPath = jmespath.search("variations",productStartData)

	finalPrice = 0
	comparablePrice = 0 
	each_finalPrice = 0
	each_comparablePrice = 0 
	if productStartData.get("pricing"):
		each_finalPrice = productStartData.get("pricing",{}).get("now",{})
		each_comparablePrice = productStartData.get("pricing",{}).get("comparable",{})

	productVariationDetails=[]
	productVariation={}
	if productVariationPath:
		if productVariationPath.get("bySizes"):
			for eachVariant in productVariationPath.get("bySizes"):
				productVariationDetails.append({
					"productId" : eachVariant.get("id"),
					"productName" : eachVariant.get("name"),
					"brand" : eachVariant.get("brand"),
					"productDescription" : eachVariant.get("description"),
					"size" : eachVariant.get("size"),
					"availability" : eachVariant.get("availability"),
					"finalPrice" : each_finalPrice,
					"comparablePrice" : each_comparablePrice

				})

			productVariation={
				"totalVariation" : productVariationPath.get("total"),
				"productVariantDetails" : productVariationDetails

			}

	if productStartData.get("pricing"):
		finalPrice = productStartData.get("pricing",{}).get("now",{})
		comparablePrice = productStartData.get("pricing",{}).get("comparable",{})

	finalData = {
		"productId" : productStartData.get("id"),
		"productUrl" : url,
		"brandId" : productStartData.get("brandDetails").get("id"),
		"brandName" : productStartData.get("brand"),
		"category" : productStartData.get("onlineHeirs",{})[0].get("category",{}),
		"subCategory" : productStartData.get("onlineHeirs",{})[0].get("subCategory",{}),
		"productName" : productStartData.get("name"),
		"productDescription" : productStartData.get("description"),
		"size" : productStartData.get("size"),
		"productLongDescription" : productStartData.get("longDescription"),
		"productVariations" : productVariation,
		"availability" : productStartData.get("availability"),
		"finalPrice" : finalPrice,
		"comparablePrice" : comparablePrice
	}
	# print(finalData)
	print(productStartData.get("id"))
	endtime = datetime.now()
	print("--------------------------------------------",endtime - starttime)
	name = encode_data(url)
	
	write_html_direct_gzip(str(json_data),name)
	insert_product(finalData)
	update_zipLinks_status(url)

def process(allLinks):
	
	with sync_playwright() as p:
		
		browser = p.chromium.launch(
			channel="chrome",
			headless=True,
			args=[
				"--disable-blink-features=AutomationControlled",
				"--blink-settings=imagesEnabled=false",
			]
		)
		
		
		context = browser.new_context(
		user_agent=getUserAgent()
		)

		page = context.new_page()
		for url in allLinks:
			extractdata(page,url)

		browser.close()
		# with open("output.json","w",encoding="utf-8") as f:
		#     json.dump(finalData,f,ensure_ascii=False,indent=4)

start = 10000
end = 15000
allLinks = fetch_zipLinks_batch(start,end)
print(len(allLinks))
process(allLinks)
# print(alllinks[0])
# process(allLinks[0])


