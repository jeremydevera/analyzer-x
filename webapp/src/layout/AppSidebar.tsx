"use client";
import React, { useEffect, useRef, useState,useCallback } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSidebar } from "../context/SidebarContext";
import {
  ChevronDownIcon,
  DocsIcon,
  DollarLineIcon,
  DownloadIcon,
  HorizontaLDots,
  PieChartIcon,
  TableIcon,
} from "../icons/index";

type NavItem = {
  name: string;
  icon: React.ReactNode;
  path?: string;
  subItems?: { name: string; path: string; pro?: boolean; new?: boolean }[];
};

// Every destination had the same grid glyph, so the rail was six identical
// squares and the icons carried no information at all — you had to read the
// label to know where you were. Each icon now says what its page DOES:
// money at work, a grid of measured rows, a download. (New Crypto, Analysis
// and LLM Models were removed on Oct 02, 2026: "remove the new crypto,
// analysis and llm models completly, i will not use them anymore".)
//
// All of them are FILLED glyphs from the shipped set. bolt.svg was the obvious
// pick for the runner and is the one icon in this family drawn as a 1.5px
// STROKE, so beside five filled shapes it read as a thinner, lighter icon —
// which is the same "these don't look like a set" complaint in a new form.
const navItems: NavItem[] = [
  // ERRORS LIVES UNDER AUTO TRADE (operator, Oct 01, 2026: first "i want it
  // under backtest tab", then "make it udner auto trade instead"). Auto Trade
  // opens a two-item group; the trading screen is still the first item.
  {
    icon: <DollarLineIcon />,
    name: "Auto Trade",
    subItems: [
      { name: "Auto Trade", path: "/trade" },
      { name: "Errors", path: "/errors" },
      // Auto Trade -> Forecast: ONE page since Oct 02, 2026 ("can i merge
      // forecast to forecast v2 since they are almost the same?") — Forecast
      // v2 with the first Forecast's Backtest a room and Rooms table under
      // it. The first page (/forecast) is off the menu, still at its address.
      { name: "Forecast", path: "/forecast-v2" },
      // Forecast v4 (operator, Nov 10, 2026: "in auto trade can you create forecast v4 but this
      // time use my backtest v4 data"): the same two questions over Backtest v4's trades.
      { name: "Forecast v4", path: "/forecast-v4" },
      // Auto trade v3 (operator, Dec 14, 2026: "create a new tab called Auto trade v3"): a practice
      // room for Backtest v3's trend strategies with written promote and demote rules.
      { name: "Auto trade v3", path: "/trade-v3" },
    ],
  },
  // v1 IS OFF THE NAV (Sep 24, 2026). The operator, three times:
  // *"fuck you, stop the v1 now and start the v2 who said to start v1?"*
  // (Sep 22), *"stop the v1 i dont need it anymore"* (Sep 24), then
  // *"disable candles v1 and backtest v1 since i already have backtestv2 and
  // candles v2"*.
  //
  // The PAGES still exist at /backtest and /candles and every v1 API route
  // still answers, deliberately: all 97 of their armed strategy/coin pairs
  // were chosen from v1 rows (`strategy_res` marks none as v2), so a live
  // trade's `#id` still has to be findable. What is switched off is STARTING
  // v1 work — the jobs refuse by name — and offering it as somewhere to go.
  // Nothing is deleted: v1 holds a year of history against v2's thirty days.
  {
    icon: <DownloadIcon />,
    name: "Candles",
    path: "/candles-v2",
  },
  {
    icon: <TableIcon />,
    name: "Backtest",
    path: "/backtest-v2",
  },
  // BACKTEST V3 (operator, Oct 23, 2026: "i dont see it in ui where is it i
  // said to create backtest v3 tab", then "Tab now, fill it later"): one coin
  // and one idea run the v3 way on request; its tested-ideas list fills when
  // the GitHub test of every idea on every coin has run.
  {
    icon: <PieChartIcon />,
    name: "Backtest v3",
    path: "/backtest-v3",
  },
  // BACKTEST V4 (operator, Nov 10, 2026: "can you do backtest v4 i want the
  // strategies stored there, then follow the format like backtest v2 where i
  // can see winrate and filter by day etc"): the Claude skills' strategies
  // with every trade, listed with Backtest v2's filters.
  {
    icon: <TableIcon />,
    name: "Backtest v4",
    path: "/backtest-v4",
  },
  // CLAUDE SKILLS (operator, Oct 15, 2026: "can you create a tab called
  // 'Claude skills' then categorize them for their function and what do
  // they do"). The page reads the skill folders through /api/claude-skills.
  {
    icon: <DocsIcon />,
    name: "Claude skills",
    path: "/claude-skills",
  },
];

const AppSidebar: React.FC = () => {
  const { isExpanded, isMobileOpen, isHovered, setIsHovered } = useSidebar();
  const pathname = usePathname();

  const renderMenuItems = (
    navItems: NavItem[],
    menuType: "main" | "others"
  ) => (
    <ul className="flex flex-col gap-4">
      {navItems.map((nav, index) => (
        <li key={nav.name}>
          {nav.subItems ? (
            <button
              onClick={() => handleSubmenuToggle(index, menuType)}
              className={`menu-item group  ${
                openSubmenu?.type === menuType && openSubmenu?.index === index
                  ? "menu-item-active"
                  : "menu-item-inactive"
              } cursor-pointer ${
                !isExpanded && !isHovered
                  ? "lg:justify-center"
                  : "lg:justify-start"
              }`}
            >
              <span
                className={` ${
                  openSubmenu?.type === menuType && openSubmenu?.index === index
                    ? "menu-item-icon-active"
                    : "menu-item-icon-inactive"
                }`}
              >
                {nav.icon}
              </span>
              {(isExpanded || isHovered || isMobileOpen) && (
                <span className={`menu-item-text`}>{nav.name}</span>
              )}
              {(isExpanded || isHovered || isMobileOpen) && (
                <ChevronDownIcon
                  className={`ml-auto w-5 h-5 transition-transform duration-200  ${
                    openSubmenu?.type === menuType &&
                    openSubmenu?.index === index
                      ? "rotate-180 text-brand-500"
                      : ""
                  }`}
                />
              )}
            </button>
          ) : (
            nav.path && (
              <Link
                href={nav.path}
                className={`menu-item group ${
                  isActive(nav.path) ? "menu-item-active" : "menu-item-inactive"
                }`}
              >
                <span
                  className={`${
                    isActive(nav.path)
                      ? "menu-item-icon-active"
                      : "menu-item-icon-inactive"
                  }`}
                >
                  {nav.icon}
                </span>
                {(isExpanded || isHovered || isMobileOpen) && (
                  <span className={`menu-item-text`}>{nav.name}</span>
                )}
              </Link>
            )
          )}
          {nav.subItems && (isExpanded || isHovered || isMobileOpen) && (
            <div
              ref={(el) => {
                subMenuRefs.current[`${menuType}-${index}`] = el;
              }}
              className="overflow-hidden transition-all duration-300"
              style={{
                height:
                  openSubmenu?.type === menuType && openSubmenu?.index === index
                    ? `${subMenuHeight[`${menuType}-${index}`]}px`
                    : "0px",
              }}
            >
              <ul className="mt-2 space-y-1 ml-9">
                {nav.subItems.map((subItem) => (
                  <li key={subItem.name}>
                    <Link
                      href={subItem.path}
                      className={`menu-dropdown-item ${
                        isActive(subItem.path)
                          ? "menu-dropdown-item-active"
                          : "menu-dropdown-item-inactive"
                      }`}
                    >
                      {subItem.name}
                      <span className="flex items-center gap-1 ml-auto">
                        {subItem.new && (
                          <span
                            className={`ml-auto ${
                              isActive(subItem.path)
                                ? "menu-dropdown-badge-active"
                                : "menu-dropdown-badge-inactive"
                            } menu-dropdown-badge `}
                          >
                            new
                          </span>
                        )}
                        {subItem.pro && (
                          <span
                            className={`ml-auto ${
                              isActive(subItem.path)
                                ? "menu-dropdown-badge-active"
                                : "menu-dropdown-badge-inactive"
                            } menu-dropdown-badge `}
                          >
                            pro
                          </span>
                        )}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </li>
      ))}
    </ul>
  );

  const [openSubmenu, setOpenSubmenu] = useState<{
    type: "main" | "others";
    index: number;
  } | null>(null);
  const [subMenuHeight, setSubMenuHeight] = useState<Record<string, number>>(
    {}
  );
  const subMenuRefs = useRef<Record<string, HTMLDivElement | null>>({});

  // const isActive = (path: string) => path === pathname;
   const isActive = useCallback((path: string) => path === pathname, [pathname]);

  useEffect(() => {
    // Check if the current path matches any submenu item
    let submenuMatched = false;
    ["main"].forEach((menuType) => {
      const items = navItems;
      items.forEach((nav, index) => {
        if (nav.subItems) {
          nav.subItems.forEach((subItem) => {
            if (isActive(subItem.path)) {
              setOpenSubmenu({
                type: menuType as "main" | "others",
                index,
              });
              submenuMatched = true;
            }
          });
        }
      });
    });

    // If no submenu item matches, close the open submenu
    if (!submenuMatched) {
      setOpenSubmenu(null);
    }
  }, [pathname,isActive]);

  useEffect(() => {
    // Set the height of the submenu items when the submenu is opened
    if (openSubmenu !== null) {
      const key = `${openSubmenu.type}-${openSubmenu.index}`;
      if (subMenuRefs.current[key]) {
        setSubMenuHeight((prevHeights) => ({
          ...prevHeights,
          [key]: subMenuRefs.current[key]?.scrollHeight || 0,
        }));
      }
    }
  }, [openSubmenu]);

  const handleSubmenuToggle = (index: number, menuType: "main" | "others") => {
    setOpenSubmenu((prevOpenSubmenu) => {
      if (
        prevOpenSubmenu &&
        prevOpenSubmenu.type === menuType &&
        prevOpenSubmenu.index === index
      ) {
        return null;
      }
      return { type: menuType, index };
    });
  };

  return (
    <aside
      className={`fixed mt-16 flex flex-col lg:mt-0 top-0 px-5 left-0 bg-white dark:bg-gray-900 dark:border-gray-800 text-gray-900 h-screen transition-all duration-300 ease-in-out z-50 border-r border-gray-200 
        ${
          isExpanded || isMobileOpen
            ? "w-[290px]"
            : isHovered
            ? "w-[290px]"
            : "w-[90px]"
        }
        ${isMobileOpen ? "translate-x-0" : "-translate-x-full"}
        lg:translate-x-0`}
      onMouseEnter={() => !isExpanded && setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div
        className={`py-8 flex  ${
          !isExpanded && !isHovered ? "lg:justify-center" : "justify-start"
        }`}
      >
        <Link href="/backtest-v2" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-500 text-base font-bold text-white">
            TA
          </span>
          {(isExpanded || isHovered || isMobileOpen) && (
            <span className="text-lg font-semibold text-gray-800 dark:text-white/90">
              Trading Agents
            </span>
          )}
        </Link>
      </div>
      <div className="flex flex-col overflow-y-auto duration-300 ease-linear no-scrollbar">
        <nav className="mb-6">
          <div className="flex flex-col gap-4">
            <div>
              <h2
                className={`mb-4 text-xs uppercase flex leading-[20px] text-gray-400 ${
                  !isExpanded && !isHovered
                    ? "lg:justify-center"
                    : "justify-start"
                }`}
              >
                {isExpanded || isHovered || isMobileOpen ? (
                  "Menu"
                ) : (
                  <HorizontaLDots />
                )}
              </h2>
              {renderMenuItems(navItems, "main")}
            </div>

            
          </div>
        </nav>
        
      </div>
    </aside>
  );
};

export default AppSidebar;
