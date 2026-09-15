from pylatex import Document, PageStyle, Head, Foot, simple_page_number, Command, UnsafeCommand, Figure
from pylatex.utils import NoEscape
import os
import datetime as dt

fpath = os.path.dirname(os.path.realpath(__file__))

class base_doc(Document):
  def __init__(self, title, date, lang, outdir, draft=False):
    super().__init__()
    self.documentclass = Command('documentclass', options=['11pt', 'a4paper'], arguments=['article'])
    #self.documentclass = Command('documentclass', options=['DIV=12'], arguments=[NoEscape(fpath+r'/resources/latex_template/hpcnrwrpt')])
    self.preamble.append(Command('usepackage', 'textgreek'))
    self.preamble.append(Command('usepackage', 'babel', options=['greek',lang]))
    self.preamble.append(Command('usepackage', 'geometry'))
    # nach din http://buerojob-blog.de/2012/11/22/din-5008-die-seitenrander/
    self.preamble.append(Command('geometry', NoEscape(r'left=2.5cm, right=2cm, top=2.7cm, bottom=2cm, bindingoffset=0mm')))
    self.preamble.append(Command('usepackage', 'pgfplots'))
    self.preamble.append(Command('usepackage', 'lmodern'))
    self.preamble.append(Command('usepackage', 'booktabs'))
    self.preamble.append(Command('usepackage', 'lscape'))
    self.preamble.append(Command('usepackage', 'rotating'))
    self.preamble.append(Command('usepackage', 'adjustbox'))
    self.preamble.append(Command('usepackage', 'hyperref'))
    self.preamble.append(Command('usepackage', 'caption'))
    self.preamble.append(Command('usepackage', 'import'))

    #This next block is needed to make the different bibliographies subsections
    renew = r'\makeatletter' + '\n'
    renew += r'\renewenvironment{thebibliography}[1]' + '\n'
    renew += r'{\subsection{\bibname}% <-- this line was changed from \chapter* to \section*' + '\n'
    renew += r'\@mkboth{\MakeUppercase\bibname}{\MakeUppercase\bibname}%' + '\n'
    renew += r'\list{\@biblabel{\@arabic\c@enumiv}}%' + '\n'
    renew += r'{\settowidth\labelwidth{\@biblabel{#1}}%' + '\n'
    renew += r'\leftmargin\labelwidth' + '\n'
    renew += r'\advance\leftmargin\labelsep' + '\n'
    renew += r'\@openbib@code' + '\n'
    renew += r'\usecounter{enumiv}%' + '\n'
    renew += r'\let\p@enumiv\@empty' + '\n'
    renew += r'\renewcommand\theenumiv{\@arabic\c@enumiv}}%' + '\n'
    renew += r'\sloppy' + '\n'
    renew += r'\clubpenalty4000' + '\n'
    renew += r'\@clubpenalty \clubpenalty' + '\n'
    renew += r'\widowpenalty4000%' + '\n'
    renew += r'\sfcode`\.\@m}' + '\n'
    renew += r'{\def\@noitemerr' + '\n'
    renew += r'{\@latex@warning{Empty thebibliography environment}}%' + '\n'
    renew += r'\endlist}' + '\n'
    renew += r'\makeatother' + '\n'
    self.preamble.append(NoEscape(renew))

    self.preamble.append(Command('usepackage', 'multibib', options = ['resetlabels']))

    if draft:
      self.preamble.append(Command('usepackage', 'draftwatermark', 'text=Preliminary'))

    self.preamble.append(NoEscape(r'\captionsetup{labelformat=empty}'))

    os.environ['TEXINPUTS'] = outdir+":"

    # Header
    lpath = NoEscape(os.path.join(fpath,'resources/logos/hpc-nrw_Kooperationsvorhaben_Logo_CMYK.eps'))
    header = PageStyle('header', header_thickness='0.5' )
    with header.create(Head('L')):
      header.append(Command('leftmark'))
      header.append(title+' '+ date)
    with header.create(Head('R')):
      header.append(Command(NoEscape(r'includegraphics[height=0.03\textheight]'), lpath))
    with header.create(Foot("C")):
      header.append(simple_page_number())
    self.preamble.append(header)
    self.change_document_style('header')

    # Preamble
    self.add_color('hpcnrwdarkblue', 'RGB', '40,69,102')
    self.add_color('hpcusage','RGB', '255,51,153')
    self.add_color('hpcavailability','RGB', '191,191,191')
    self.add_color('hpccapacity','RGB', '89,89,89')
    self.preamble.append(Command('title', NoEscape(title)))
    self.preamble.append(Command('author', NoEscape(r'HPC.nrw\thanks{Contact: contact-ap4@hpc.nrw}')))
    self.preamble.append(Command('date', NoEscape(date)))
    self.preamble.append(Command('makeatletter'))
    globalcolor_comm = UnsafeCommand('newcommand', r'\globalcolor', options=1, \
                    extra_arguments=r'\color{#1}\global\let\default@color\current@color')
    self.preamble.append(globalcolor_comm)
    self.preamble.append(Command('makeatother'))
    self.preamble.append(Command('AtBeginDocument', NoEscape(r'\globalcolor{hpcnrwdarkblue}')))
    self.preamble.append(NoEscape(r'\def\mathdefault#1{#1}'))

    # Title page
    self.append(Command('begin','titlepage'))
    self.append(Command('maketitle'))
    self.append(Command('fancyfoot',''))
    self.append(Command('fancyhead',''))
    self.append(Command('renewcommand',arguments=[NoEscape(r'\headrulewidth'), '0pt']))
    self.append(Command('thispagestyle','fancy'))
    with self.create(Figure(position='h!')) as logo:
      logo.add_image(os.path.join(fpath,'resources/logos/hpc-nrw_Kooperationsvorhaben_Logo_CMYK.eps'))
    self.append(Command('end','titlepage'))
    self.append(Command('tableofcontents'))
    self.append(Command('fancyfoot',''))
    self.append(Command('thispagestyle','fancy'))
    self.append(Command('clearpage'))
    with self.create(Foot("C")):
      self.append(simple_page_number())
    self.append(Command('thispagestyle','fancy'))

  def generate_site_text(self, site): 
    #include optional manually written introduction
    intro_file = os.path.join(fpath,'resources','texts',site['sitename']+"_Introduction.tex")
    if os.path.isfile(intro_file):
      self.append(NoEscape(r'{\small'))
      self.append(Command('input', NoEscape(intro_file)))
      self.append(NoEscape(r'}'))
      self.append("\n\n"+NoEscape(r'\vspace{1cm}')+"\n\n")

    #publication information
    if 'theses' in site:
      for thesis in site['theses']:
        if thesis['year'] == site['year']:
          string = ""
          string += r'Over the course of ' + str(thesis['year']) + r', the ' + site['fullname'] + r' HPC infrastructure was used in the creation of '

          if 'combined' in thesis:
            string += str(thesis['combined']) + r' Bachelor and Master theses '
          else:
            string += str(thesis['bachelor']) + r' Bachelor and ' + str(thesis['master']) + r' Master theses '

          string += r'as well as ' + str(thesis['phd']) + r' PhD dissertations.'

          self.append(NoEscape(string))
          break
    
  def generate_cluster_text(self, cluster, year):
    report_begin = dt.date(year=year,month=1,day=1)
    report_end = dt.date(year=year,month=12,day=31)

    date_format = "%d.%m.%Y"

    if 'operation' in cluster:
      for period in cluster['operation']:
        period_begin = dt.datetime.strptime(period['begin'],"%Y-%m-%d").date()
        if 'end' in period:
            period_end = dt.datetime.strptime(period['end'],"%Y-%m-%d").date()
        else:
          period_end = dt.date(year=3000,month=12,day=31)

        if period_begin <= report_end and period_end > report_begin:
          string = r'The \emph{'
          string += period['name'] if 'name' in period else cluster['fullname']
          string += r'}'
          string += r' Tier-' + str(cluster['tier']) if 'tier' in cluster else ''
          string += r' cluster started operation on ' + period_begin.strftime(date_format)

          if 'end' in period:
            if period_end <= report_end:
              string += r' and reached the end of its operational lifespan on ' + period_end.strftime(date_format) + r'.'
            else:
              string += r' and will reach the end of its operational lifespan on ' + period_end.strftime(date_format) + r'.'
          else:
            string += r'.'

          if 'vendor' in period:
            string += r' The hardware was provided by ' + period['vendor']

            if 'procurement' in period:
              string += " for a total of {:.1f} million euro.".format(int(period['procurement'])/1e6)
            else:
              string += r'.'

          self.append(NoEscape(string))


  def add_site(self, site):
    self.append(Command('section', site['fullname']))

    logopath = os.path.join(fpath,'resources/logos',site['shortname']+".png")
    self.append(NoEscape(r'\begin{center}'))
    self.append(NoEscape(r'\includegraphics[width=0.7\textwidth]{'+logopath+r'}'))
    self.append(NoEscape(r'\end{center}'))

    self.generate_site_text(site)
    self.add_clearpage()

  def add_cluster(self, cluster, year):
    self.append(Command('subsection', cluster['fullname']))
    self.generate_cluster_text(cluster, year)

  def add_site_cluster(self, site, cluster):
    self.append(Command('section', site['fullname'] + ': ' + cluster['fullname']))

    logopath = os.path.join(fpath,'resources/logos',site['shortname']+".png")
    self.append(NoEscape(r'\begin{center}'))
    self.append(NoEscape(r'\includegraphics[width=0.7\textwidth]{'+logopath+r'}'))
    self.append(NoEscape(r'\end{center}'))

    self.generate_site_text(site)
    self.generate_cluster_text(cluster, site['year'])
    self.add_clearpage()

  def add_clearpage(self):
    self.append(Command('clearpage'))

  def add_plot_type(self, combined: bool, section: dict, sitename: str) -> None:
    if combined:
      self.append(Command('subsection', section['title']))
    else:
      self.append(Command('subsubsection', section['title']))

    description_type = section['metric'] + "_" + section['groupby']
    description_folder = os.path.join(fpath, 'resources', 'texts')
    site_path = os.path.join(description_folder, sitename + "_" + description_type+".tex")
    default_path = os.path.join(description_folder, "Default_" + description_type+".tex")

    if os.path.isfile(site_path):
      self.append(NoEscape(r'{\small'))
      self.append(Command('input', NoEscape(site_path)))
      self.append(NoEscape(r'}'))
    elif os.path.isfile(default_path):
      self.append(NoEscape(r'{\small'))
      self.append(Command('input', NoEscape(default_path)))
      self.append(NoEscape(r'}'))

  def add_plot(self, plot):
    if 'paragraph' in plot:
        self.append(Command('subsubsection*', plot['paragraph']))

    self.append(Command('begin','center'))
    if plot["format"] == "table":
      self.append(NoEscape(r'\setlength\tabcolsep{3pt}'))
      self.append(NoEscape(r'\input{')+NoEscape(plot["path"])+NoEscape(r'}'))
    elif plot["format"] == "pgf":
      #we need to use the import package for rasterized boxplots, as they create extra files that are included directly
      #the import package takes care of path inclusion issues that occur otherwise
      directory,file = os.path.split(plot["path"])
      self.append(NoEscape(r'\adjustbox{max width=\textwidth}{\subimport{'+NoEscape(directory)+r'}{'+NoEscape(file)+r'}}'))
    else:
      self.append(NoEscape(r'\includegraphics[width=\textwidth]{'+NoEscape(plot["path"])+NoEscape(r'}')))

    self.append(Command('end','center'))

  def add_publication_chapter(self):
    self.append(Command('section', 'Publications'))

  def add_publications(self, site):
    publication_path = os.path.join(fpath,'resources','publications',site['sitename']+"_"+str(site['year'])+".bib")
    if os.path.isfile(publication_path):
      self.preamble.append(NoEscape(r'\newcites{'+site['shortname']+r'}{'+site['fullname']+r'}'))
      self.append(NoEscape(r'\nocite'+site['shortname']+r'{*}'))
      self.append(NoEscape(r'\bibliography'+site['shortname']+r'{'+publication_path+r'}'))
      self.append(NoEscape(r'\bibliographystyle'+site['shortname']+r'{abbrv}'))
