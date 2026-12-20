<!DOCTYPE html>
<html>
<?php
chdir('..');
include "bin/basics.php";
$pif = GetPageInfo("other");
DoHead($pif);
DoPageHeader($pif);
?>

<ul>
<li><a href="/sets/carry/">Carry Cases</a>
<li><a href="/series/heritage/">Heritage Series</a>
</ul>

<a href=".."><div class="textbutton">BACK</div> to the main index.</a>

<?php
DoButtonComment($pif);
DoFoot($pif); ?>
</html>
