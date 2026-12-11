package com.tristinbaker.defide.ui

import android.net.Uri
import androidx.browser.customtabs.CustomTabsIntent
import androidx.compose.animation.AnimatedContentTransitionScope
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.foundation.background
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.LibraryBooks
import androidx.compose.material.icons.automirrored.filled.MenuBook
import androidx.compose.material.icons.automirrored.filled.OpenInNew
import androidx.compose.material.icons.filled.Book
import androidx.compose.material.icons.filled.Circle
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Schedule
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.VolunteerActivism
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DrawerValue
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.ModalNavigationDrawer
import androidx.activity.compose.BackHandler
import androidx.compose.material3.NavigationDrawerItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDrawerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.tristinbaker.defide.ui.theme.LocalEInkMode
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.tristinbaker.defide.ui.bible.BibleBookmarksScreen
import com.tristinbaker.defide.ui.catechism.BaltimoreCatechismScreen
import com.tristinbaker.defide.ui.catechism.CompendiumCatechismScreen
import com.tristinbaker.defide.ui.bible.BibleChapterScreen
import com.tristinbaker.defide.ui.bible.BibleHomeScreen
import com.tristinbaker.defide.ui.bible.BibleReaderScreen
import com.tristinbaker.defide.ui.divineoffice.DivineOfficeHomeScreen
import com.tristinbaker.defide.ui.divineoffice.DivineOfficeReaderScreen
import com.tristinbaker.defide.ui.divineoffice.DivineOfficeViewModel
import com.tristinbaker.defide.ui.home.HomeScreen
import com.tristinbaker.defide.ui.novena.NovenaDetailScreen
import com.tristinbaker.defide.ui.novena.NovenaListScreen
import com.tristinbaker.defide.ui.novena.NovenaProgressScreen
import com.tristinbaker.defide.ui.novena.NovenaSessionScreen
import com.tristinbaker.defide.ui.prayers.PrayerDetailScreen
import com.tristinbaker.defide.ui.prayers.PrayerSearchScreen
import com.tristinbaker.defide.ui.bible.BibleViewModel
import com.tristinbaker.defide.ui.rosary.RosaryHomeScreen
import com.tristinbaker.defide.ui.rosary.RosarySessionScreen
import com.tristinbaker.defide.ui.saints.SaintDetailScreen
import com.tristinbaker.defide.ui.saints.SaintsListScreen
import com.tristinbaker.defide.ui.confession.ConfessionScreen
import com.tristinbaker.defide.ui.promises.PromisesScreen
import com.tristinbaker.defide.ui.settings.HowToUseScreen
import com.tristinbaker.defide.ui.settings.SettingsScreen
import com.tristinbaker.defide.ui.settings.SettingsViewModel
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.ui.res.stringResource
import com.tristinbaker.defide.R
import com.tristinbaker.defide.data.preferences.AppRite
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import java.util.Locale

private data class DrawerItem(
    val route: String,
    val label: String,
    val icon: androidx.compose.ui.graphics.vector.ImageVector,
)

@Composable
private fun rememberDrawerItems() = listOf(
    DrawerItem("home",      stringResource(R.string.nav_home),      Icons.Default.Home),
    DrawerItem("rosary",    stringResource(R.string.nav_rosary),    Icons.Default.Circle),
    DrawerItem("bible",     stringResource(R.string.nav_bible),     Icons.AutoMirrored.Filled.MenuBook),
    DrawerItem("catechism",           stringResource(R.string.nav_catechism),           Icons.AutoMirrored.Filled.LibraryBooks),
    DrawerItem("loth",      stringResource(R.string.nav_loth),      Icons.Default.Schedule),
    DrawerItem("prayers",   stringResource(R.string.nav_prayers),   Icons.Default.Star),
    DrawerItem("novena",    stringResource(R.string.nav_novenas),   Icons.Default.Book),
    DrawerItem("saints",      stringResource(R.string.nav_saints),      Icons.Default.Person),
    DrawerItem("confession",  stringResource(R.string.nav_confession),  Icons.Default.Edit),
    DrawerItem("promises",    stringResource(R.string.nav_promises),    Icons.Default.VolunteerActivism),
)

private const val CCC_URL_EN = "https://usccb.cld.bz/Catechism-of-the-Catholic-Church2/7"
private const val CCC_URL_PT = "https://www.vatican.va/archive/cathechism_po/index_new/prima-pagina-cic_po.html"
private const val CCC_URL_FR = "https://www.vatican.va/archive/FRA0013/_INDEX.HTM"
private const val LOTH_URL = "https://hoursvibe.com/"

@Composable
private fun LocaleWrapper(language: String, content: @Composable () -> Unit) {
    val context = LocalContext.current
    val localizedContext = remember(language, context) {
        val locale = Locale.forLanguageTag(language)
        val config = android.content.res.Configuration(context.resources.configuration)
        config.setLocale(locale)
        val localizedResources = context.createConfigurationContext(config).resources
        // Wrap in a ContextWrapper so hiltViewModel() can still traverse the chain
        // and find the ComponentActivity via baseContext.
        object : android.content.ContextWrapper(context) {
            override fun getResources() = localizedResources
        }
    }
    CompositionLocalProvider(LocalContext provides localizedContext) {
        content()
    }
}

@Composable
fun DeFideApp() {
    val navController = rememberNavController()
    val drawerState = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    var showCatechismDialog by remember { mutableStateOf(false) }
    var showLothDialog by remember { mutableStateOf(false) }
    val settingsViewModel: SettingsViewModel = androidx.hilt.navigation.compose.hiltViewModel()
    val prefs by settingsViewModel.preferences.collectAsState()

    val cccUrl = when {
        prefs.appLanguage.startsWith("pt") -> CCC_URL_PT
        prefs.appLanguage == "fr"          -> CCC_URL_FR
        else                               -> CCC_URL_EN
    }

    // Outer wrapper: UI chrome (drawer labels, nav) in "en" for Traditional,
    // in app language for Modern and Latin.
    val uiLanguage = if (prefs.appRite == AppRite.TRADITIONAL) "en" else prefs.appLanguage
    LocaleWrapper(uiLanguage) {
        // Inner wrapper: content in the full app language (la for Latin/Traditional).
        LocaleWrapper(prefs.appLanguage) {
            DeFideAppContent(
                navController = navController,
                drawerState = drawerState,
                scope = scope,
                context = context,
                showCatechismDialog = showCatechismDialog,
                onShowCatechismDialog = { showCatechismDialog = it },
                cccUrl = cccUrl,
                showLothDialog = showLothDialog,
                onShowLothDialog = { showLothDialog = it },
                language = prefs.appLanguage,
            )
        }
    }
}

@Composable
private fun DeFideAppContent(
    navController: androidx.navigation.NavHostController,
    drawerState: androidx.compose.material3.DrawerState,
    scope: kotlinx.coroutines.CoroutineScope,
    context: android.content.Context,
    showCatechismDialog: Boolean,
    onShowCatechismDialog: (Boolean) -> Unit,
    cccUrl: String,
    showLothDialog: Boolean,
    onShowLothDialog: (Boolean) -> Unit,
    language: String,
) {
    val openDrawer: () -> Unit = { scope.launch { drawerState.open() } }
    val closeDrawer: () -> Unit = { scope.launch { drawerState.close() } }

    val backStackEntry by navController.currentBackStackEntryAsState()
    val currentRoute = backStackEntry?.destination?.route
    val drawerItems = rememberDrawerItems()

    // Resolve dialog strings here (in LocaleWrapper scope) so the AlertDialog,
    // which creates its own composition root, receives already-resolved Strings.
    val catechismTitle = stringResource(R.string.catechism_dialog_title)
    val catechismText = stringResource(R.string.catechism_dialog_text)
    val catechismOptionCcc = stringResource(R.string.catechism_option_ccc)
    val catechismOptionBaltimore = stringResource(R.string.catechism_option_baltimore)
    val catechismOptionCompendium = stringResource(R.string.catechism_option_compendium)
    val lothTitle = stringResource(R.string.loth_dialog_title)
    val lothText = stringResource(R.string.loth_dialog_text)
    val lothOptionOnline = stringResource(R.string.loth_option_online)
    val lothOptionOffline = stringResource(R.string.loth_option_offline)
    val cancelLabel = stringResource(R.string.action_cancel)

    if (showCatechismDialog) {
        AlertDialog(
            onDismissRequest = { onShowCatechismDialog(false) },
            title = { Text(catechismTitle) },
            text = {
                Column {
                    Text(catechismText)
                    Spacer(modifier = Modifier.height(12.dp))
                    OutlinedButton(
                        onClick = {
                            onShowCatechismDialog(false)
                            CustomTabsIntent.Builder().build().launchUrl(context, Uri.parse(cccUrl))
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(catechismOptionCcc)
                    }
                    Spacer(modifier = Modifier.height(8.dp))
                    OutlinedButton(
                        onClick = {
                            onShowCatechismDialog(false)
                            navController.navigate("compendium_catechism") {
                                popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(catechismOptionCompendium)
                    }
                    Spacer(modifier = Modifier.height(8.dp))
                    OutlinedButton(
                        onClick = {
                            onShowCatechismDialog(false)
                            navController.navigate("baltimore_catechism") {
                                popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(catechismOptionBaltimore)
                    }
                }
            },
            confirmButton = {},
            dismissButton = {
                TextButton(onClick = { onShowCatechismDialog(false) }) { Text(cancelLabel) }
            },
        )
    }

    if (showLothDialog) {
        AlertDialog(
            onDismissRequest = { onShowLothDialog(false) },
            title = { Text(lothTitle) },
            text = {
                Column {
                    Text(lothText)
                    Spacer(modifier = Modifier.height(12.dp))
                    OutlinedButton(
                        onClick = {
                            onShowLothDialog(false)
                            CustomTabsIntent.Builder().build().launchUrl(context, Uri.parse(LOTH_URL))
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(lothOptionOnline)
                    }
                    Spacer(modifier = Modifier.height(8.dp))
                    OutlinedButton(
                        onClick = {
                            onShowLothDialog(false)
                            navController.navigate("divine_office_home") {
                                popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(lothOptionOffline)
                    }
                }
            },
            confirmButton = {},
            dismissButton = {
                TextButton(onClick = { onShowLothDialog(false) }) { Text(cancelLabel) }
            },
        )
    }

    ModalNavigationDrawer(
        drawerState = drawerState,
        drawerContent = {
            ModalDrawerSheet(drawerContainerColor = androidx.compose.material3.MaterialTheme.colorScheme.background) {
                // Scrollable so Settings stays reachable on short screens
                Column(modifier = Modifier.verticalScroll(rememberScrollState())) {
                    Text(
                        "De Fide",
                        modifier = Modifier.padding(start = 28.dp, top = 24.dp, bottom = 16.dp),
                        style = androidx.compose.material3.MaterialTheme.typography.titleLarge,
                        color = androidx.compose.material3.MaterialTheme.colorScheme.primary,
                    )
                    HorizontalDivider(modifier = Modifier.padding(bottom = 8.dp))
                    drawerItems.forEach { item ->
                        val isExternalLink = item.route == "catechism" || item.route == "loth"
                        NavigationDrawerItem(
                            icon = { Icon(item.icon, contentDescription = null) },
                            label = { Text(item.label) },
                            badge = if (isExternalLink) ({
                                Icon(
                                    Icons.AutoMirrored.Filled.OpenInNew,
                                    contentDescription = null,
                                    modifier = Modifier.size(16.dp),
                                    tint = androidx.compose.material3.MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }) else null,
                            selected = currentRoute == item.route,
                            onClick = {
                                closeDrawer()
                                if (item.route == "catechism") {
                                    onShowCatechismDialog(true)
                                } else if (item.route == "loth") {
                                    onShowLothDialog(true)
                                } else {
                                    navController.navigate(item.route) {
                                        popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                                        launchSingleTop = true
                                        // Never restore state for Rosary: always land on the mystery-picker home screen,
                                        // even if the user previously navigated into a session mid-way.
                                        restoreState = item.route != "rosary"
                                    }
                                }
                            },
                            modifier = Modifier.padding(horizontal = 12.dp),
                        )
                    }
                    HorizontalDivider(modifier = Modifier.padding(vertical = 8.dp))
                    NavigationDrawerItem(
                        icon = { Icon(Icons.Default.Settings, contentDescription = null) },
                        label = { Text(stringResource(R.string.nav_settings)) },
                        selected = currentRoute == "settings",
                        onClick = {
                            closeDrawer()
                            navController.navigate("settings")
                        },
                        modifier = Modifier.padding(horizontal = 12.dp),
                    )
                }
            }
        },
    ) {
        DeFideNavHost(
            navController = navController,
            openDrawer = openDrawer,
            language = language,
        )
    }
    BackHandler(enabled = drawerState.isOpen) {
        scope.launch { drawerState.close() }
    }
}

/** Parses "Luke 1:26–38" → (bookName="Luke", chapter=1, verse=26), or null. */
private fun parseScripture(ref: String): Triple<String, Int, Int>? {
    val match = Regex("""^(.+?)\s+(\d+):(\d+)""").find(ref.trim()) ?: return null
    return Triple(
        match.groupValues[1].trim(),
        match.groupValues[2].toIntOrNull() ?: return null,
        match.groupValues[3].toIntOrNull() ?: return null,
    )
}

@Composable
private fun DeFideNavHost(
    navController: NavHostController,
    openDrawer: () -> Unit,
    language: String,
) {
    // Shared BibleViewModel for scripture → Bible navigation (books read lazily, not collected as state)
    val bibleViewModel: BibleViewModel = androidx.hilt.navigation.compose.hiltViewModel()
    val navScope = rememberCoroutineScope()
    val eInk = LocalEInkMode.current

    // Reset the restore flag whenever the user leaves the Bible section so that
    // returning to Bible from another section always auto-navigates to the last chapter.
    val currentBackStackEntry by navController.currentBackStackEntryAsState()
    LaunchedEffect(currentBackStackEntry) {
        val route = currentBackStackEntry?.destination?.route
        if (route != null && !route.startsWith("bible")) {
            bibleViewModel.hasRestoredPosition = false
        }
    }

    NavHost(
        navController = navController,
        startDestination = "home",
        modifier = Modifier.background(MaterialTheme.colorScheme.background),
        enterTransition = {
            if (eInk) EnterTransition.None
            else slideIntoContainer(AnimatedContentTransitionScope.SlideDirection.Start, tween(300)) +
                fadeIn(tween(300))
        },
        exitTransition = {
            if (eInk) ExitTransition.None
            else slideOutOfContainer(AnimatedContentTransitionScope.SlideDirection.Start, tween(300))
        },
        popEnterTransition = {
            if (eInk) EnterTransition.None
            else slideIntoContainer(AnimatedContentTransitionScope.SlideDirection.End, tween(300)) +
                fadeIn(tween(300))
        },
        popExitTransition = {
            if (eInk) ExitTransition.None
            else slideOutOfContainer(AnimatedContentTransitionScope.SlideDirection.End, tween(300))
        },
    ) {
        // Home
        composable("home") {
            HomeScreen(
                onOpenDrawer = openDrawer,
                onPrayRosary = { mysteryId -> navController.navigate("rosary/session/$mysteryId") },
                onVerseClicked = { translationId, bookNumber, chapter, verse ->
                    navController.navigate("bible/$translationId/book/$bookNumber/chapter/$chapter?verse=$verse")
                },
                onSaintClicked = { saintId -> navController.navigate("saint_detail/$saintId") },
            )
        }

        // Settings
        composable("settings") {
            SettingsScreen(
                onBack = { navController.popBackStack() },
                onHowToUse = { navController.navigate("how_to_use") },
            )
        }
        composable("how_to_use") {
            HowToUseScreen(onBack = { navController.popBackStack() })
        }

        // Rosary
        composable("rosary") {
            RosaryHomeScreen(
                onStartSession = { mysteryId -> navController.navigate("rosary/session/$mysteryId") },
                onOpenDrawer = openDrawer,
            )
        }
        composable(
            "rosary/session/{mysteryId}",
            arguments = listOf(navArgument("mysteryId") { type = NavType.StringType }),
        ) { backStack ->
            RosarySessionScreen(
                mysteryId = backStack.arguments?.getString("mysteryId") ?: "",
                onBack = { navController.popBackStack() },
                onFinished = { navController.popBackStack() },
                onScriptureClicked = { ref ->
                    val parsed = parseScripture(ref) ?: return@RosarySessionScreen
                    val (bookName, chapter, verse) = parsed
                    navScope.launch {
                        val book = bibleViewModel.books.first { it.isNotEmpty() }.find {
                            it.fullName.equals(bookName, ignoreCase = true) ||
                            it.shortName.equals(bookName, ignoreCase = true) ||
                            it.drName.equals(bookName, ignoreCase = true)
                        } ?: return@launch
                        navController.navigate("bible/${bibleViewModel.selectedTranslationId.value}/book/${book.bookNumber}/chapter/$chapter?verse=$verse")
                    }
                },
            )
        }

        // Bible
        composable("bible") {
            LaunchedEffect(Unit) {
                if (!bibleViewModel.hasRestoredPosition) {
                    bibleViewModel.hasRestoredPosition = true
                    val pos = bibleViewModel.getLastBiblePosition()
                    if (pos != null) {
                        val (tid, bn, ch) = pos
                        navController.navigate("bible/$tid/book/$bn/chapter/$ch")
                    }
                }
            }
            BibleHomeScreen(
                onBookSelected = { translationId, bookNumber ->
                    navController.navigate("bible/$translationId/book/$bookNumber")
                },
                onBookmarksSelected = { navController.navigate("bible/bookmarks") },
                onOpenDrawer = openDrawer,
                onVerseSelected = { translationId, bookNumber, chapter, verse ->
                    navController.navigate("bible/$translationId/book/$bookNumber/chapter/$chapter?verse=$verse")
                },
            )
        }
        composable("bible/bookmarks") {
            BibleBookmarksScreen(
                onBookmarkSelected = { translationId, bookNumber, chapter, verse ->
                    navController.navigate("bible/$translationId/book/$bookNumber/chapter/$chapter?verse=$verse")
                },
                onBack = { navController.popBackStack() },
            )
        }
        composable(
            "bible/{translationId}/book/{bookNumber}",
            arguments = listOf(
                navArgument("translationId") { type = NavType.StringType },
                navArgument("bookNumber") { type = NavType.IntType },
            ),
        ) { backStack ->
            BibleChapterScreen(
                translationId = backStack.arguments?.getString("translationId") ?: "",
                bookNumber = backStack.arguments?.getInt("bookNumber") ?: 1,
                onChapterSelected = { translationId, bookNumber, chapter ->
                    navController.navigate("bible/$translationId/book/$bookNumber/chapter/$chapter")
                },
                onBack = { navController.popBackStack() },
            )
        }
        composable(
            "bible/{translationId}/book/{bookNumber}/chapter/{chapter}?verse={verse}",
            arguments = listOf(
                navArgument("translationId") { type = NavType.StringType },
                navArgument("bookNumber") { type = NavType.IntType },
                navArgument("chapter") { type = NavType.IntType },
                navArgument("verse") { type = NavType.IntType; defaultValue = 1 },
            ),
        ) { backStack ->
            val translationId = backStack.arguments?.getString("translationId") ?: ""
            val bookNumber = backStack.arguments?.getInt("bookNumber") ?: 1
            val chapter = backStack.arguments?.getInt("chapter") ?: 1
            val verse = backStack.arguments?.getInt("verse") ?: 1
            BibleReaderScreen(
                translationId = translationId,
                bookNumber = bookNumber,
                chapter = chapter,
                scrollToVerse = verse,
                onBack = { navController.popBackStack() },
                onPrevChapter = {
                    navController.navigate("bible/$translationId/book/$bookNumber/chapter/${chapter - 1}") {
                        popUpTo("bible/$translationId/book/$bookNumber/chapter/$chapter") { inclusive = true }
                    }
                },
                onNextChapter = {
                    navController.navigate("bible/$translationId/book/$bookNumber/chapter/${chapter + 1}") {
                        popUpTo("bible/$translationId/book/$bookNumber/chapter/$chapter") { inclusive = true }
                    }
                },
            )
        }

        // Prayers
        composable("prayers") {
            PrayerSearchScreen(
                onPrayerSelected = { id -> navController.navigate("prayers/$id") },
                onOpenDrawer = openDrawer,
            )
        }
        composable(
            "prayers/{id}",
            arguments = listOf(navArgument("id") { type = NavType.StringType }),
        ) { backStack ->
            PrayerDetailScreen(
                prayerId = backStack.arguments?.getString("id") ?: "",
                onBack = { navController.popBackStack() },
            )
        }

        // Novenas — "novena/progress" before "novena/{id}" to avoid collision
        composable("novena") {
            NovenaListScreen(
                onNovenaSelected = { id -> navController.navigate("novena/$id") },
                onProgressSelected = { navController.navigate("novena/progress") },
                onOpenDrawer = openDrawer,
            )
        }
        composable("novena/progress") {
            NovenaProgressScreen(
                onNovenaSelected = { novenaId, progressId ->
                    navController.navigate("novena/$novenaId/session/$progressId")
                },
                onBack = { navController.popBackStack() },
            )
        }
        composable(
            "novena/{id}",
            arguments = listOf(navArgument("id") { type = NavType.StringType }),
        ) { backStack ->
            NovenaDetailScreen(
                novenaId = backStack.arguments?.getString("id") ?: "",
                onStartSession = { novenaId, progressId ->
                    navController.navigate("novena/$novenaId/session/$progressId")
                },
                onBack = { navController.popBackStack() },
            )
        }
        composable(
            "novena/{novenaId}/session/{progressId}",
            arguments = listOf(
                navArgument("novenaId") { type = NavType.StringType },
                navArgument("progressId") { type = NavType.StringType },
            ),
        ) { backStack ->
            NovenaSessionScreen(
                novenaId = backStack.arguments?.getString("novenaId") ?: "",
                progressId = backStack.arguments?.getString("progressId") ?: "",
                onBack = { navController.popBackStack() },
            )
        }

        // Divine Office — both screens share a single ViewModel instance
        composable("divine_office_home") {
            val divineOfficeViewModel: DivineOfficeViewModel = androidx.hilt.navigation.compose.hiltViewModel()
            DivineOfficeHomeScreen(
                viewModel = divineOfficeViewModel,
                onOfficeClick = { navController.navigate("divine_office_reader") },
                onBack = { navController.popBackStack() },
            )
        }

        composable("divine_office_reader") { backStackEntry ->
            val homeEntry = runCatching { navController.getBackStackEntry("divine_office_home") }.getOrElse { backStackEntry }
            val divineOfficeViewModel: DivineOfficeViewModel = androidx.hilt.navigation.compose.hiltViewModel(homeEntry)
            DivineOfficeReaderScreen(
                viewModel = divineOfficeViewModel,
                onBack = { navController.popBackStack() },
            )
        }

        // Baltimore Catechism
        composable("baltimore_catechism") {
            BaltimoreCatechismScreen(
                onBack = { navController.popBackStack() },
                onQuestionClick = { /* TODO: navigate to detail */ },
            )
        }

        // Compendium of the Catechism
        composable("compendium_catechism") {
            CompendiumCatechismScreen(
                onBack = { navController.popBackStack() },
                onQuestionClick = { },
            )
        }

        // Saints
        composable("saints") {
            SaintsListScreen(
                onBack = { navController.popBackStack() },
                onSaintClick = { saintId -> navController.navigate("saint_detail/$saintId") },
            )
        }
        composable(
            "saint_detail/{saintId}",
            arguments = listOf(navArgument("saintId") { type = NavType.StringType }),
        ) { backStack ->
            val saintId = backStack.arguments?.getString("saintId") ?: return@composable
            SaintDetailScreen(
                saintId = saintId,
                language = language,
                onBack = { navController.popBackStack() },
            )
        }

        // Confession
        composable("confession") {
            ConfessionScreen(onBack = { navController.popBackStack() })
        }

        // Promises
        composable("promises") {
            PromisesScreen(onBack = { navController.popBackStack() })
        }
    }
}
