<?php
// Preview only: apply site/tt21/customizer.json to Twenty Twenty-One + Twentig, as the checklist
// (dist/tt21-customizer.md) asks a person to do on the live site.
require '/wordpress/wp-load.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
wp_set_current_user(1);

function quics_media_id($file) {
	$existing = get_posts(['post_type' => 'attachment', 'title' => pathinfo($file, PATHINFO_FILENAME), 'numberposts' => 1]);
	if ($existing) return $existing[0]->ID;
	$tmp = wp_tempnam();
	copy('/quics/assets/media/' . $file, $tmp);
	return media_handle_sideload(['name' => $file, 'tmp_name' => $tmp], 0);
}

$cfg = json_decode(file_get_contents('/quics/site/tt21/customizer.json'), true);
foreach ($cfg['settings'] as $s) {
	$v = $s['value'];
	if (is_array($v) && isset($v['media'])) {
		$v = quics_media_id($v['media']);
	} elseif (is_array($v) && isset($v['wp_block'])) {
		$v = get_page_by_title($v['wp_block'], OBJECT, 'wp_block')->ID;
	} elseif (is_array($v) && isset($v['nav_menu'])) {
		$v = array_map(fn($slug) => wp_get_nav_menu_object($slug)->term_id, $v['nav_menu']);
	} elseif ($s['id'] === 'background_color') {
		$v = ltrim($v, '#');
	}
	set_theme_mod($s['id'], $v);
}

// Empty the footer widget area: the footer is the "QuICS footer" pattern.
$sidebars = get_option('sidebars_widgets', []);
foreach ($sidebars as $area => $widgets) {
	if (is_array($widgets) && $area !== 'wp_inactive_widgets') $sidebars[$area] = [];
}
update_option('sidebars_widgets', $sidebars);
