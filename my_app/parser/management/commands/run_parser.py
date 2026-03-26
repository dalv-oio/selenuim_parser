from bs4 import BeautifulSoup as bs

from my_app.parser.models import Product 

from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import NoSuchElementException, WebDriverException, InvalidSessionIdException

from django.core.management.base import BaseCommand, CommandError

import re
import time
from pprint import pprint


class Command(BaseCommand):
    
    def parse_with_bs4(self, html: str) -> dict:
        
        """The method accepts HTML pages, parses the required data, and sends it to the database."""
        
        title = None
        product_code = None
        manufacturer = None
        price_regular = None
        price_promo = None
        availability = None
        color = None
        memory = None
        screen_diagonal = None
        screen_resolution = None
        reviews_count = None
        
        with open("files/parser_work.html", "w", encoding="utf-8") as file:
            file.write(html)
        
        
        with open("files/parser_work.html", "r", encoding="utf-8") as file:
            src = file.read() 
    
        soup = bs(src, "lxml")
        
        characteristics = {}
        image_urls = []
        
        
        try:
            data = soup.find("div", class_="br-body br-body-product")
        except AttributeError:
            data = None
        
        if data is None:
            raise CommandError("Container not found on page!")
        
        try:
            title = data.find("span", class_="product-clean-name").text
        except AttributeError:
            pass
            
        
        all_charact = data.find_all("div", class_="br-pr-chr-item") or []
        
        for items in all_charact:
        
    # all characteristics ---------------------------------
    
            try:
                block_item = items.find("div")
                charact_items = block_item.find_all("div")
                for item in charact_items:
                    raw_key_charact = item.find("span")
                    raw_value_charact = raw_key_charact.find_next_sibling("span").get_text(" ", strip=True).replace('\xa0', ' ')
                    value_charact = re.sub(r'\s+', ' ', raw_value_charact).replace(' ,', ',').strip()
                    key_charact = raw_key_charact.text
                    characteristics[key_charact] = value_charact
            except AttributeError:
                pass            
    # color ----------------------------------------

            try:
                item_lable = items.find("span", string="Колір")
                if item_lable:
                    color = item_lable.find_next_sibling("span").text.strip()
            except AttributeError:
                pass
                
    # memory ----------------------------------------

            try:
                item_lable = items.find("span", string="Вбудована пам'ять")
                if item_lable:
                    memory = item_lable.find_next_sibling("span").text.strip()
            except AttributeError:
                pass

    # manufacturer -----------------------------------

            try:
                item_lable = items.find("span", string="Виробник")
                if item_lable:
                    manufacturer = item_lable.find_next_sibling("span").text.strip()
            except AttributeError:
                pass        
                
    # screen_diagonal ---------------------------------------

            try:
                item_lable = items.find("span", string="Діагональ екрану")
                if item_lable:
                    screen_diagonal = item_lable.find_next_sibling("span").text.strip()
            except AttributeError:
                pass
                
    # screen_resolution -------------------------------------

            try:
                item_lable = items.find("span", string="Роздільна здатність екрану")
                if item_lable:
                    screen_resolution = item_lable.find_next_sibling("span").text.strip()
            except AttributeError:
                pass
            
    # price_regular ------------------------------------------

        try:
            block_price_regular = data.find("div", class_="price-wrapper")
            price_regular = block_price_regular.find("span").get_text("",strip=True)
        except AttributeError:
            pass
            
    # price_promo --------------------------------------------

        try:
            block_price_promo = data.find_all("div", class_="price-wrapper")
            for item_price in block_price_promo:
                raw_price_promo = item_price.find("span", class_="red-price")
                if raw_price_promo:
                    price_promo = raw_price_promo.get_text(" ", strip=True)
                else:
                    price_promo = None
        except AttributeError:
            pass
            
    # availability -------------------------------------------

        try:
            availability = data.find("div", class_="availability").get_text(strip=True)
        except AttributeError:
            pass
            
    # product_code -------------------------------------------
    
        try:
            raw_product_code = data.find("div", attrs={"id": "product_code"})
            product_code = raw_product_code.find("span", class_="br-pr-code-val").text
        except AttributeError:
            pass

    # reviews_count ------------------------------------------
    
        try:
            block_reviews = data.find("div", class_="fast-navigation-comments-body")
            reviews_count = block_reviews.find("span").get_text()
        except AttributeError:
            pass
            
    # title --------------------------------------------------
    
        try:
            block_title = data.find("div", class_="br-pr-tblock br-pr-chr-wrap")
            title = block_title.find("span", class_="product-clean-name").text
        except AttributeError:
            pass
        
    # all photos of product -----------------------------------
    
        try:
            block_img = data.find("div", class_="slick-track")
            if block_img:
                divs_img = block_img.find_all("div")
                for items_img in divs_img:
                    image = items_img.find("img", class_="br-main-img").get("src")
                    if image:
                        image_urls.append(image)
        except AttributeError:
            pass
        
        
        product_data = {
            "title": title,
            "product_code": product_code,
            "manufacturer": manufacturer,
            "price_regular": price_regular,
            "price_promo": price_promo,
            "availability": availability,
            "color": color,
            "memory": memory,
            "screen_diagonal": screen_diagonal,
            "screen_resolution": screen_resolution,
            "reviews_count": reviews_count,
            "image_urls": image_urls,
            "characteristics": characteristics
        }
        
        pprint(product_data, width=50)
        
        product, created = Product.objects.get_or_create(**product_data)
        
        if created:
            self.stdout.write(self.style.SUCCESS(f"OK: {title}"))
        else:
            self.stdout.write(self.style.NOTICE(f"error: {title} already created"))
        
    def handle(self, *args, **options) -> str:
        
        """The method searches for a product to parse using Selenium"""
    
        # write in " url =  '' " website url.        

        url = ""
    

        service = Service(executable_path=ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
        
        try:
            driver.get(url=url)
            time.sleep(5)
        except (WebDriverException, InvalidSessionIdException):
            return
        
        # search placeholder and entering the product name
        
        try:
            search_input = driver.find_element("xpath", "//input[@class='quick-search-input']")
            search_input.clear()
            
            # write in "search_input.send_keys('  ')" product full name. !!! Important product name must be phone name !!!

            search_input.send_keys("Apple iPhone 16 128GB Black")
            
            time.sleep(2)
        except NoSuchElementException:
            return 

        # search "search button"
        
        try:
            search_button = driver.find_element("xpath", "//input[@class='search-button-first-form']")
            driver.execute_script("arguments[0].click();", search_button)
            time.sleep(3)
        except NoSuchElementException:
            return

        # search first product in product list
        
        try:
            products = driver.find_elements("xpath", "//div[contains(@class, 'product-wrapper')]")
            if products:
                first_product = products[0]
                block_url = first_product.find_element("xpath", ".//div[contains(@class, 'br-pp-img')]/a")
                driver.execute_script("arguments[0].click();", block_url)
                time.sleep(3)
                
        # get html code for func "parse_with_bs4"
        
                product_html = driver.page_source
                self.parse_with_bs4(product_html)
            else:
                self.stdout.write(self.style.WARNING("Список товаров пуст"))
        except NoSuchElementException:
            return

        
        finally:
            driver.quit()
        