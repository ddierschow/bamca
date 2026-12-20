<!DOCTYPE html>
<html>
<?php
include "../bin/basics.php";
$pif = GetPageInfo("error");
DoHead($pif);
DoPageHeader($pif);
?> 

<h2>Error 404 encountered:  Page not found.</h2>

<img src="/pic/man/var/l_mb439-09.jpg" class="centered">
<div class="center"><i>Please enjoy this model instead.</i></div>

<?php
DoPageFooter($pif);
DoFoot($pif);
?>
</html>
