# procedure crawler (seed, num_targets)
    # targets_found ← 0, frontier ← [seed], seen ← {seed}
        # while frontier is not empty do
        # url ← frontier.removeFirst()
        # html ← fetchHTML(url)
        # if target_page (html)
            # facultyName ← extractFacultyName(html)
            # targets_found = targets_found + 1
        # else
            # facultyName ← null
        # end if
        # storePage(url, facultyName, html)
        # if targets_found = num_targets
            # clear_frontier()
        # else
            # links ← extractLinks(html)
            # for each link in links that is not in seen do
                # seen.add(link)
                # frontier.add(link)
            # end for
        # end if
    # end while
# end procedure
