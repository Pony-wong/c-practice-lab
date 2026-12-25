#include <stdio.h>
#include <string.h>

int main(void) {
    char word[21];
    scanf("%20s", word);
    if (strcmp(word, "sesame") == 0) {
        printf("open\n");
    } else {
        printf("wrong\n");
    }
    return 0;
}
