.PHONY: test demo generate catalog clean

test:
	python3 -m unittest discover -s tests -v

demo:
	python3 examples/demo.py

generate:
	python3 -m image_pipeline generate "a calm ocean at sunset" --style landscape --palette ocean

catalog:
	python3 -m image_pipeline catalog

clean:
	rm -rf output __pycache__ image_pipeline/__pycache__ tests/__pycache__
