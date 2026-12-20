GIT = /usr/local/bin/git
RM = /bin/rm
DATE != date +'%Y%m%d'
FLAKE8 = /usr/local/bin/flake8

all: test

test:
	./checks.py

coverage:
	coverage run -m unittest discover > test.out

deploy: clean
	$(GIT) reset --hard HEAD
	$(GIT) pull
	$(GIT) pull --tags
	./filsys.py v
	./filsys.py f

clean:
	$(RM) -f *~ __pycache__/*.pyc

lint:
	$(FLAKE8)

dumpdb:
	@echo "This is looking for the database root password."
	@echo "Dumping to bamca"
	mysqldump -u root -p bamca > ../sql/bamca.mysql.$(DATE)
	git add ../sql/bamca.mysql.$(DATE)
	@echo "Dumping to buser"
	mysqldump -u root -p buser | python ../sql/scrub.py > ../sql/buser.mysql.$(DATE)
	git add ../sql/buser.mysql.$(DATE)
